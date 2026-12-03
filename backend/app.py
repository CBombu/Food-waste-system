"""FastAPI application for Component A shelf monitoring ingestion and product registry."""

from contextlib import asynccontextmanager
from datetime import timezone

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Product, Reading, Sensor
from backend.schemas import ProductCreate, ProductRead, ReadingCreate, ReadingRead, SensorRead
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
