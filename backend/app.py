"""FastAPI application for Component A shelf monitoring ingestion and product registry."""

from contextlib import asynccontextmanager
from datetime import timezone

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.alerts import AlertConfig, evaluate_alerts_for_sensor
from backend.database import get_db
from backend.depletion import compute_depletion_metrics
from backend.models import Alert, Product, Reading, Sensor
from backend.schemas import (
    AlertEvaluateRequest,
    AlertRead,
    ProductCreate,
    ProductRead,
    ReadingCreate,
    ReadingRead,
    SensorRead,
    SensorStockStatus,
)
from backend.seed_db import init_db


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
