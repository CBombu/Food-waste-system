"""SQLAlchemy ORM models for Component A shelf monitoring."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Float, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


class Store(Base):
    """Retail store location."""

    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str | None] = mapped_column(String(120), nullable=True)

    aisles: Mapped[list["Aisle"]] = relationship(back_populates="store", cascade="all, delete-orphan")


class Aisle(Base):
    """Aisle within a store."""

    __tablename__ = "aisles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    store: Mapped["Store"] = relationship(back_populates="aisles")
    shelves: Mapped[list["Shelf"]] = relationship(back_populates="aisle", cascade="all, delete-orphan")


class Shelf(Base):
    """Monitored shelf tray mapped by a QR/RFID tag."""

    __tablename__ = "shelves"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aisle_id: Mapped[int] = mapped_column(ForeignKey("aisles.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    qr_rfid_tag: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)

    aisle: Mapped["Aisle"] = relationship(back_populates="shelves")
    sensors: Mapped[list["Sensor"]] = relationship(back_populates="shelf", cascade="all, delete-orphan")


class Product(Base):
    """Produce item stocked on a shelf."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("unit_weight_g > 0", name="ck_products_unit_weight_positive"),
        CheckConstraint("supplier_lead_time_hours > 0", name="ck_products_lead_time_positive"),
        CheckConstraint("expected_sales_rate_g_per_hr >= 0", name="ck_products_sales_rate_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    unit_weight_g: Mapped[float] = mapped_column(Float, nullable=False)
    supplier_lead_time_hours: Mapped[float] = mapped_column(Float, nullable=False)
    expected_sales_rate_g_per_hr: Mapped[float] = mapped_column(Float, nullable=False)
    is_simulated: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    sensors: Mapped[list["Sensor"]] = relationship(back_populates="product")


class Sensor(Base):
    """Weight sensor node (physical ESP32 in future work, Python simulator in prototype)."""

    __tablename__ = "sensors"

    sensor_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    shelf_id: Mapped[int] = mapped_column(ForeignKey("shelves.id", ondelete="CASCADE"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    is_simulated: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    shelf: Mapped["Shelf"] = relationship(back_populates="sensors")
    product: Mapped["Product"] = relationship(back_populates="sensors")
    readings: Mapped[list["Reading"]] = relationship(back_populates="sensor", cascade="all, delete-orphan")


class Reading(Base):
    """Time-stamped tray weight reading from a sensor."""

    __tablename__ = "readings"
    __table_args__ = (
        UniqueConstraint("sensor_id", "timestamp", name="uq_readings_sensor_timestamp"),
        CheckConstraint("weight_g >= 0", name="ck_readings_weight_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[str] = mapped_column(ForeignKey("sensors.sensor_id", ondelete="CASCADE"), nullable=False)
    timestamp: Mapped[str] = mapped_column(String(40), nullable=False)
    weight_g: Mapped[float] = mapped_column(Float, nullable=False)
    is_simulated: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    sensor: Mapped["Sensor"] = relationship(back_populates="readings")


class Alert(Base):
    """Reorder suggestion or spoilage-risk flag generated from shelf readings."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[str] = mapped_column(ForeignKey("sensors.sensor_id", ondelete="CASCADE"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    projected_stockout_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    mock_channel_payload: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_simulated: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    sensor: Mapped["Sensor"] = relationship()
    product: Mapped["Product"] = relationship()
