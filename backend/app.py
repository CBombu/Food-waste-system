"""FastAPI application for Component A shelf monitoring ingestion and product registry."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.alerts import AlertConfig, evaluate_alerts_for_sensor
from backend.auth import create_access_token, hash_password, require_owner, verify_password
from backend.crop_advisory.baseline import (
    build_weekly_series,
    compute_past_only_baseline,
    load_processed_prices,
)
from backend.crop_advisory.crop_calendar import apply_natural_cycle_filter
from backend.crop_advisory.demand_signal import compute_anonymised_demand_signals
from backend.crop_advisory.matching import rank_crops_for_farmer
from backend.crop_advisory.scarcity import compute_scarcity_ranking
from backend.database import get_db
from backend.depletion import compute_depletion_metrics
from backend.models import Alert, FarmerProfile, OwnerAccount, PlantingOutcome, Product, Reading, Sensor
from backend.schemas import (
    AggregatedProductSummary,
    AlertEvaluateRequest,
    AlertRead,
    AnonymisedDemandSignalRead,
    FarmerAdvisoryResponse,
    FarmerProfileRead,
    FarmerRecommendationRead,
    FilteredCropItem,
    OwnerAccountCreate,
    OwnerLoginRequest,
    OwnerLoginResponse,
    OwnerProfileRead,
    PlantingOutcomeCreate,
    PlantingOutcomeRead,
    ProductCreate,
    ProductRead,
    ReadingCreate,
    ReadingRead,
    ScarcityForecastItem,
    SensorRead,
    SensorStockStatus,
    WeeklyBaselinePoint,
    WeeklyWastageReport,
)
from backend.seed_db import init_db, seed_default_owner


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure database tables exist when the API server starts."""
    init_db()
    yield


app = FastAPI(
    title="Smart Food Wastage Management API",
    description="Software prototype ingestion API for shelf weight monitoring (uses SIMULATED sensor data).",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/auth/login", response_model=OwnerLoginResponse)
def login_owner(
    payload: OwnerLoginRequest,
    db: Session = Depends(get_db),
) -> OwnerLoginResponse:
    """Authenticate a store owner against their salted scrypt password hash."""
    # Ensure default SIMULATED prototype owner exists on first launch.
    if db.query(OwnerAccount).count() == 0:
        seed_default_owner(db)

    username = payload.username.strip()
    owner = db.query(OwnerAccount).filter(OwnerAccount.username == username).first()
    if owner is None or not verify_password(payload.password, owner.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(username=owner.username, role=owner.role)
    return OwnerLoginResponse(
        access_token=token,
        owner=OwnerProfileRead.model_validate(owner),
    )


@app.post("/auth/register", response_model=OwnerProfileRead, status_code=status.HTTP_201_CREATED)
def register_owner(
    payload: OwnerAccountCreate,
    _current_owner: OwnerAccount = Depends(require_owner),
    db: Session = Depends(get_db),
) -> OwnerAccount:
    """Allow a signed-in owner to create another hashed-password owner account."""
    username = payload.username.strip()
    if db.query(OwnerAccount).filter(OwnerAccount.username == username).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{username}' already exists",
        )
    new_owner = OwnerAccount(
        username=username,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="owner",
        is_simulated=1,
    )
    db.add(new_owner)
    db.commit()
    db.refresh(new_owner)
    return new_owner


@app.get("/auth/me", response_model=OwnerProfileRead)
def get_current_owner(
    current_owner: OwnerAccount = Depends(require_owner),
) -> OwnerAccount:
    """Return the authenticated store owner's profile."""
    return current_owner


@app.get("/owner/summary")
def get_owner_summary(
    current_owner: OwnerAccount = Depends(require_owner),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Protected owner-only operational summary."""
    return {
        "owner": current_owner.username,
        "sensors_count": db.query(Sensor).count(),
        "alerts_count": db.query(Alert).count(),
        "farmers_count": db.query(FarmerProfile).count(),
        "outcomes_count": db.query(PlantingOutcome).count(),
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    """Basic readiness check."""
    return {"status": "ok", "mode": "SIMULATED_PROTOTYPE"}


@app.get("/products", response_model=list[ProductRead])
def list_products(db: Session = Depends(get_db)) -> list[Product]:
    """Return all registered products."""
    return db.query(Product).order_by(Product.id).all()


@app.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> Product:
    """Register a new product with unit weight and supplier lead time."""
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@app.get("/sensors", response_model=list[SensorRead])
def list_sensors(db: Session = Depends(get_db)) -> list[Sensor]:
    """Return all registered shelf sensors."""
    return db.query(Sensor).order_by(Sensor.sensor_id).all()


@app.get("/readings", response_model=list[ReadingRead])
def list_readings(
    sensor_id: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[Reading]:
    """Return recent weight readings, optionally filtered by sensor_id."""
    query = db.query(Reading)
    if sensor_id is not None:
        query = query.filter(Reading.sensor_id == sensor_id)
    return query.order_by(Reading.timestamp.desc(), Reading.id.desc()).limit(limit).all()


@app.post("/readings", response_model=ReadingRead, status_code=status.HTTP_201_CREATED)
def ingest_reading(payload: ReadingCreate, db: Session = Depends(get_db)) -> Reading:
    """Validate and store a sensor weight reading (rejects unknown, negative, duplicate, future)."""
    sensor = db.query(Sensor).filter(Sensor.sensor_id == payload.sensor_id).first()
    if sensor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sensor '{payload.sensor_id}' is not registered",
        )

    normalized_ts = payload.timestamp.astimezone(timezone.utc).isoformat()
    duplicate = (
        db.query(Reading)
        .filter(Reading.sensor_id == payload.sensor_id, Reading.timestamp == normalized_ts)
        .first()
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate reading for sensor '{payload.sensor_id}' at '{normalized_ts}'",
        )

    reading = Reading(
        sensor_id=payload.sensor_id,
        timestamp=normalized_ts,
        weight_g=payload.weight_g,
        is_simulated=payload.is_simulated,
    )
    db.add(reading)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate reading for sensor '{payload.sensor_id}' at '{normalized_ts}'",
        ) from exc

    db.refresh(reading)
    return reading


def _compute_sensor_metrics(sensor: Sensor, db: Session):
    """Fetch readings for a sensor and compute its depletion metrics."""
    rows = (
        db.query(Reading.timestamp, Reading.weight_g)
        .filter(Reading.sensor_id == sensor.sensor_id)
        .order_by(Reading.timestamp.asc())
        .all()
    )
    return compute_depletion_metrics(
        readings=[(row[0], row[1]) for row in rows],
        unit_weight_g=sensor.product.unit_weight_g,
    )


def _build_sensor_stock_status(sensor: Sensor, db: Session) -> SensorStockStatus:
    """Compute depletion metrics for a registered sensor using its stored readings."""
    metrics = _compute_sensor_metrics(sensor, db)
    return SensorStockStatus(
        sensor_id=sensor.sensor_id,
        store_name=sensor.shelf.aisle.store.name,
        aisle_name=sensor.shelf.aisle.name,
        shelf_code=sensor.shelf.code,
        qr_rfid_tag=sensor.shelf.qr_rfid_tag,
        product_id=sensor.product.id,
        product_name=sensor.product.name,
        category=sensor.product.category,
        unit_weight_g=sensor.product.unit_weight_g,
        latest_timestamp=metrics.latest_timestamp,
        latest_weight_g=metrics.latest_weight_g,
        estimated_units=metrics.estimated_units,
        depletion_rate_g_per_hr=metrics.depletion_rate_g_per_hr,
        depletion_rate_units_per_hr=metrics.depletion_rate_units_per_hr,
        hours_until_stockout=metrics.hours_until_stockout,
        projected_stockout_at=metrics.projected_stockout_at,
        restock_intervals_ignored=metrics.restock_intervals_ignored,
        depleting_intervals_used=metrics.depleting_intervals_used,
        status=metrics.status,
        is_simulated=sensor.is_simulated,
    )


@app.get("/analytics/stock", response_model=list[SensorStockStatus])
def get_all_stock_status(db: Session = Depends(get_db)) -> list[SensorStockStatus]:
    """Return live stock count, depletion rate, and stock-out time for every sensor."""
    sensors = db.query(Sensor).order_by(Sensor.sensor_id).all()
    return [_build_sensor_stock_status(sensor, db) for sensor in sensors]


@app.get("/sensors/{sensor_id}/status", response_model=SensorStockStatus)
def get_sensor_stock_status(sensor_id: str, db: Session = Depends(get_db)) -> SensorStockStatus:
    """Return live stock count, depletion rate, and stock-out time for one sensor."""
    sensor = db.query(Sensor).filter(Sensor.sensor_id == sensor_id).first()
    if sensor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sensor '{sensor_id}' is not registered",
        )
    return _build_sensor_stock_status(sensor, db)


@app.get("/analytics/alerts", response_model=list[AlertRead])
def list_alerts(
    alert_type: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[Alert]:
    """Return persisted reorder suggestions and spoilage-risk flags."""
    query = db.query(Alert)
    if alert_type is not None:
        query = query.filter(Alert.alert_type == alert_type)
    return query.order_by(Alert.id.desc()).limit(limit).all()


@app.post("/analytics/alerts/evaluate", response_model=list[AlertRead])
def evaluate_alerts(
    overrides: AlertEvaluateRequest | None = None,
    db: Session = Depends(get_db),
) -> list[Alert]:
    """Evaluate all sensors against configurable thresholds and persist new alerts."""
    cfg_input = overrides or AlertEvaluateRequest()
    config = AlertConfig(
        spoilage_ratio_threshold=cfg_input.spoilage_ratio_threshold,
        soft_fruit_spoilage_ratio_threshold=cfg_input.soft_fruit_spoilage_ratio_threshold,
        reorder_lead_time_buffer_hours=cfg_input.reorder_lead_time_buffer_hours,
    )

    newly_created: list[Alert] = []
    sensors = db.query(Sensor).order_by(Sensor.sensor_id).all()
    for sensor in sensors:
        metrics = _compute_sensor_metrics(sensor, db)
        candidates = evaluate_alerts_for_sensor(
            sensor_id=sensor.sensor_id,
            shelf_code=sensor.shelf.code,
            product_id=sensor.product.id,
            product_name=sensor.product.name,
            category=sensor.product.category,
            supplier_lead_time_hours=sensor.product.supplier_lead_time_hours,
            expected_sales_rate_g_per_hr=sensor.product.expected_sales_rate_g_per_hr,
            metrics=metrics,
            is_simulated=sensor.is_simulated,
            config=config,
        )
        for cand in candidates:
            existing = (
                db.query(Alert)
                .filter(
                    Alert.sensor_id == cand.sensor_id,
                    Alert.alert_type == cand.alert_type,
                    Alert.reason == cand.reason,
                )
                .first()
            )
            if existing is not None:
                continue
            alert = Alert(
                sensor_id=cand.sensor_id,
                product_id=cand.product_id,
                alert_type=cand.alert_type,
                reason=cand.reason,
                projected_stockout_at=cand.projected_stockout_at,
                mock_channel_payload=cand.mock_channel_payload,
                is_simulated=cand.is_simulated,
            )
            db.add(alert)
            newly_created.append(alert)

    if newly_created:
        db.commit()
        for alert in newly_created:
            db.refresh(alert)
    return newly_created


@app.get("/analytics/weekly-report", response_model=WeeklyWastageReport)
def get_weekly_report(db: Session = Depends(get_db)) -> WeeklyWastageReport:
    """Return a SIMULATED weekly shelf summary and per-product store aggregation."""
    statuses = get_all_stock_status(db)
    alerts = db.query(Alert).all()
    total_readings = db.query(Reading).count()

    total_weight_g = sum(s.latest_weight_g or 0.0 for s in statuses)
    total_units = sum(s.estimated_units or 0.0 for s in statuses)
    restocks = sum(s.restock_intervals_ignored for s in statuses)
    reorder_count = sum(1 for a in alerts if a.alert_type == "REORDER_SUGGESTION")
    spoilage_alerts = [a for a in alerts if a.alert_type == "SPOILAGE_RISK"]

    product_names_by_id = {s.product_id: s.product_name for s in statuses}
    flagged_products = sorted({product_names_by_id.get(a.product_id, str(a.product_id)) for a in spoilage_alerts})

    grouped: dict[int, list[SensorStockStatus]] = {}
    for item in statuses:
        grouped.setdefault(item.product_id, []).append(item)

    aggregated: list[AggregatedProductSummary] = []
    for prod_id, items in sorted(grouped.items()):
        rates = [i.depletion_rate_g_per_hr for i in items if i.depletion_rate_g_per_hr is not None]
        avg_rate = round(sum(rates) / len(rates), 2) if rates else None
        aggregated.append(
            AggregatedProductSummary(
                product_id=prod_id,
                product_name=items[0].product_name,
                category=items[0].category,
                sensor_count=len(items),
                total_weight_g=round(sum(i.latest_weight_g or 0.0 for i in items), 2),
                total_estimated_units=round(sum(i.estimated_units or 0.0 for i in items), 2),
                avg_depletion_rate_g_per_hr=avg_rate,
                is_simulated=1 if any(i.is_simulated for i in items) else 0,
            )
        )

    return WeeklyWastageReport(
        mode="SIMULATED",
        generated_at=datetime.now(timezone.utc).isoformat(),
        active_sensors=len(statuses),
        total_readings=total_readings,
        total_stock_kg=round(total_weight_g / 1000.0, 2),
        total_estimated_units=round(total_units, 2),
        restock_events_detected=restocks,
        reorder_suggestions_count=reorder_count,
        spoilage_risk_count=len(spoilage_alerts),
        flagged_spoilage_products=flagged_products,
        aggregated_products=aggregated,
        benchmark_note=(
            "SIMULATED prototype summary only (no live store pilot yet). "
            "Proposal benchmark (Kumara et al., 2018): Rs. 216,000/month average supermarket loss per outlet."
        ),
    )


@app.get("/advisory/baseline", response_model=list[WeeklyBaselinePoint])
def get_seasonal_baseline(
    item: str = Query(default="Carrot"),
    market: str = Query(default="Dambulla"),
    price_type: str = Query(default="Wholesale", alias="type"),
    as_of_date: str | None = Query(default=None),
    limit: int = Query(default=26, ge=1, le=600),
) -> list[WeeklyBaselinePoint]:
    """Return weekly prices and past-only seasonal baselines for a Sri Lankan vegetable."""
    daily = load_processed_prices()
    subset = daily[
        (daily["Item"] == item) & (daily["Market"] == market) & (daily["Type"] == price_type)
    ]
    if subset.empty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No price data for item='{item}', market='{market}', type='{price_type}'",
        )

    weekly = build_weekly_series(subset, as_of_date=as_of_date)
    baseline_df = compute_past_only_baseline(weekly).tail(limit)

    def _opt_float(val):
        return None if val is None or (isinstance(val, float) and val != val) else float(val)

    return [
        WeeklyBaselinePoint(
            item=row["Item"],
            market=row["Market"],
            type=row["Type"],
            week_start=row["week_start"].strftime("%Y-%m-%d"),
            iso_year=int(row["iso_year"]),
            week_of_year=int(row["week_of_year"]),
            weekly_price_lkr=float(row["weekly_price_lkr"]),
            days_observed=int(row["days_observed"]),
            baseline_price_lkr=_opt_float(row["baseline_price_lkr"]),
            baseline_q25_lkr=_opt_float(row["baseline_q25_lkr"]),
            baseline_q75_lkr=_opt_float(row["baseline_q75_lkr"]),
            prior_years_count=int(row["prior_years_count"]),
            ratio_to_baseline=_opt_float(row["ratio_to_baseline"]),
            status=str(row["status"]),
        )
        for _, row in baseline_df.iterrows()
    ]


@app.get("/advisory/demand-signal", response_model=list[AnonymisedDemandSignalRead])
def get_anonymised_demand_signal(db: Session = Depends(get_db)) -> list[AnonymisedDemandSignalRead]:
    """Return anonymised, aggregated retail depletion signal from Component A (marked SIMULATED)."""
    signals = compute_anonymised_demand_signals(db)
    return [AnonymisedDemandSignalRead(**s.__dict__) for s in signals]


@app.get("/advisory/scarcity", response_model=list[ScarcityForecastItem])
def get_scarcity_ranking(
    market: str | None = Query(default=None),
    price_type: str = Query(default="Wholesale", alias="type"),
    as_of_date: str | None = Query(default=None),
    threshold: float = Query(default=40.0, ge=0, le=100),
    limit: int = Query(default=20, ge=1, le=100),
    include_simulated_demand: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> list[ScarcityForecastItem]:
    """Return crops ranked by 4-to-8-week scarcity score using only past data (and optional SIMULATED retail signal)."""
    daily = load_processed_prices()
    demand_map = (
        {s.item: s for s in compute_anonymised_demand_signals(db)}
        if include_simulated_demand
        else None
    )
    ranked = compute_scarcity_ranking(
        daily,
        as_of_date=as_of_date,
        market=market,
        price_type=price_type,
        scarcity_threshold=threshold,
        demand_signals=demand_map,
    )
    return [ScarcityForecastItem(**r.__dict__) for r in ranked[:limit]]


@app.get("/advisory/viable-crops", response_model=list[FilteredCropItem])
def get_viable_crops(
    district: str = Query(default="Badulla"),
    target_month: int = Query(default=3, ge=1, le=12, alias="month"),
    market: str | None = Query(default="Dambulla"),
    price_type: str = Query(default="Wholesale", alias="type"),
    as_of_date: str | None = Query(default=None),
    threshold: float = Query(default=40.0, ge=0, le=100),
    viable_only: bool = Query(default=False),
) -> list[FilteredCropItem]:
    """Run scarcity scoring FIRST, then apply the DOA Natural-Cycle Constraint Filter."""
    daily = load_processed_prices()
    ranked = compute_scarcity_ranking(
        daily,
        as_of_date=as_of_date,
        market=market,
        price_type=price_type,
        scarcity_threshold=threshold,
    )
    filtered = apply_natural_cycle_filter(ranked, district=district, target_month=target_month)
    if viable_only:
        filtered = [c for c in filtered if c.eligibility == "VIABLE"]
    return [
        FilteredCropItem(
            item=c.item,
            market=c.market,
            scarcity_score=c.scarcity_score,
            scarcity_flag=c.scarcity_flag,
            scarcity_reason=c.scarcity_reason,
            eligibility=c.eligibility,
            filter_reason=c.filter_reason,
            growing_duration_days=c.growing_duration_days,
            seasons=list(c.seasons),
            source_urls=list(c.source_urls),
        )
        for c in filtered
    ]


@app.get("/advisory/farmers", response_model=list[FarmerProfileRead])
def list_farmers(
    district: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[FarmerProfile]:
    """Return registered SIMULATED farmer profiles, optionally filtered by district."""
    query = db.query(FarmerProfile)
    if district is not None and district != "ALL":
        query = query.filter(FarmerProfile.district == district)
    return query.order_by(FarmerProfile.id).all()


@app.get("/advisory/farmers/{farmer_id}/recommendations", response_model=FarmerAdvisoryResponse)
def get_farmer_recommendations(
    farmer_id: int,
    target_month: int = Query(default=3, ge=1, le=12, alias="month"),
    market: str | None = Query(default="Dambulla"),
    price_type: str = Query(default="Wholesale", alias="type"),
    as_of_date: str | None = Query(default=None),
    limit: int = Query(default=3, ge=1, le=3),
    include_simulated_demand: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> FarmerAdvisoryResponse:
    """Return 2-3 ranked, non-mandatory crop suggestions for one SIMULATED farmer."""
    farmer = db.query(FarmerProfile).filter(FarmerProfile.id == farmer_id).first()
    if farmer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Farmer '{farmer_id}' not found",
        )

    daily = load_processed_prices()
    demand_map = (
        {s.item: s for s in compute_anonymised_demand_signals(db)}
        if include_simulated_demand
        else None
    )
    ranked_scarcity = compute_scarcity_ranking(
        daily,
        as_of_date=as_of_date,
        market=market,
        price_type=price_type,
        demand_signals=demand_map,
    )
    filtered = apply_natural_cycle_filter(
        ranked_scarcity,
        district=farmer.district,
        target_month=target_month,
    )
    recs = rank_crops_for_farmer(
        farmer_name=farmer.name,
        district=farmer.district,
        land_extent_acres=farmer.land_extent_acres,
        irrigation_type=farmer.irrigation_type,
        past_crops=farmer.past_crops,
        filtered_candidates=filtered,
        max_suggestions=limit,
        is_simulated=farmer.is_simulated,
    )
    return FarmerAdvisoryResponse(
        farmer=FarmerProfileRead.model_validate(farmer),
        target_month=target_month,
        recommendations=[
            FarmerRecommendationRead(
                rank=r.rank,
                crop_name=r.crop_name,
                market=r.market,
                scarcity_score=r.scarcity_score,
                match_score=r.match_score,
                growing_duration_days=r.growing_duration_days,
                non_mandatory=r.non_mandatory,
                reason=r.reason,
                mock_sms_text=r.mock_sms_text,
                source_urls=list(r.source_urls),
                is_simulated=r.is_simulated,
            )
            for r in recs
        ],
    )


@app.get("/advisory/outcomes", response_model=list[PlantingOutcomeRead])
def list_planting_outcomes(
    farmer_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[PlantingOutcome]:
    """List logged planting outcomes, optionally filtered by farmer_id."""
    query = db.query(PlantingOutcome)
    if farmer_id is not None:
        query = query.filter(PlantingOutcome.farmer_id == farmer_id)
    return query.order_by(PlantingOutcome.id.desc()).limit(limit).all()


@app.post("/advisory/outcomes", response_model=PlantingOutcomeRead, status_code=status.HTTP_201_CREATED)
def log_planting_outcome(
    payload: PlantingOutcomeCreate,
    db: Session = Depends(get_db),
) -> PlantingOutcome:
    """Record a farmer's actual planted crop and optional harvest yield."""
    farmer = db.query(FarmerProfile).filter(FarmerProfile.id == payload.farmer_id).first()
    if farmer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Farmer '{payload.farmer_id}' not found",
        )
    outcome = PlantingOutcome(**payload.model_dump())
    db.add(outcome)
    db.commit()
    db.refresh(outcome)
    return outcome
