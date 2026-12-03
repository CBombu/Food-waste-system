"""Create SQLite tables via SQLAlchemy and seed initial SIMULATED store/product data."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from backend.auth import hash_password
from backend.database import Base, DEFAULT_DB_PATH, SessionLocal, engine
from backend.models import Aisle, FarmerProfile, OwnerAccount, Product, Reading, Sensor, Shelf, Store


def init_db() -> None:
    """Create all database tables if they do not exist yet."""
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)


def seed_default_owner(db: Session) -> int:
    """Insert the default SIMULATED prototype owner account (hashed password) idempotently."""
    existing = db.query(OwnerAccount).filter(OwnerAccount.username == "owner").first()
    if existing is None:
        db.add(
            OwnerAccount(
                username="owner",
                full_name="Colombo Pilot Mart Owner [SIMULATED]",
                password_hash=hash_password("owner123"),
                role="owner",
                is_simulated=1,
            )
        )
        db.commit()
    return db.query(OwnerAccount).count()


def seed_simulated_farmers(db: Session) -> int:
    """Insert initial SIMULATED farmer profiles idempotently."""
    if db.query(FarmerProfile).count() == 0:
        farmers = [
            FarmerProfile(
                name="Kamal Perera [SIMULATED]",
                district="Badulla",
                land_extent_acres=1.5,
                irrigation_type="irrigated",
                past_crops="Carrot, Cabbage",
                is_simulated=1,
            ),
            FarmerProfile(
                name="Nimali Bandara [SIMULATED]",
                district="Nuwara Eliya",
                land_extent_acres=0.75,
                irrigation_type="irrigated",
                past_crops="Potato (Local), Carrot",
                is_simulated=1,
            ),
            FarmerProfile(
                name="Ruwan Jayasinghe [SIMULATED]",
                district="Matale",
                land_extent_acres=2.0,
                irrigation_type="mixed",
                past_crops="Big Onion (Local), Pumpkin",
                is_simulated=1,
            ),
            FarmerProfile(
                name="Sitha Kumari [SIMULATED]",
                district="Anuradhapura",
                land_extent_acres=2.5,
                irrigation_type="rainfed",
                past_crops="Green Chilli, Red Onion (Local)",
                is_simulated=1,
            ),
            FarmerProfile(
                name="Thilak Silva [SIMULATED]",
                district="Hambantota",
                land_extent_acres=1.2,
                irrigation_type="irrigated",
                past_crops="Pumpkin, Snake gourd",
                is_simulated=1,
            ),
        ]
        db.add_all(farmers)
        db.commit()
    return db.query(FarmerProfile).count()


def seed_simulated_data(db: Session, include_readings: bool = True) -> dict[str, int]:
    """Insert initial SIMULATED hierarchy, products, sensors, and optional readings."""
    existing_store = db.query(Store).filter(Store.name == "Colombo Pilot Mart [SIMULATED]").first()
    if existing_store is None:
        store = Store(name="Colombo Pilot Mart [SIMULATED]", location="Colombo")
        db.add(store)
        db.flush()

        aisle_veg = Aisle(store_id=store.id, name="Aisle 1 - Vegetables [SIMULATED]")
        aisle_fruit = Aisle(store_id=store.id, name="Aisle 2 - Fruits [SIMULATED]")
        db.add_all([aisle_veg, aisle_fruit])
        db.flush()

        shelf_1 = Shelf(aisle_id=aisle_veg.id, code="S1-TRAY-01", qr_rfid_tag="SIM-QR-001")
        shelf_2 = Shelf(aisle_id=aisle_veg.id, code="S1-TRAY-02", qr_rfid_tag="SIM-QR-002")
        shelf_3 = Shelf(aisle_id=aisle_veg.id, code="S1-TRAY-03", qr_rfid_tag="SIM-QR-003")
        shelf_4 = Shelf(aisle_id=aisle_fruit.id, code="S2-TRAY-01", qr_rfid_tag="SIM-QR-004")
        db.add_all([shelf_1, shelf_2, shelf_3, shelf_4])
        db.flush()

        prod_carrot = Product(
            name="Carrot [SIMULATED]",
            category="vegetable",
            unit_weight_g=100.0,
            supplier_lead_time_hours=24.0,
            expected_sales_rate_g_per_hr=400.0,
            is_simulated=1,
        )
        prod_beans = Product(
            name="Beans [SIMULATED]",
            category="vegetable",
            unit_weight_g=50.0,
            supplier_lead_time_hours=24.0,
            expected_sales_rate_g_per_hr=300.0,
            is_simulated=1,
        )
        prod_tomato = Product(
            name="Tomato [SIMULATED]",
            category="vegetable",
            unit_weight_g=90.0,
            supplier_lead_time_hours=18.0,
            expected_sales_rate_g_per_hr=350.0,
            is_simulated=1,
        )
        prod_banana = Product(
            name="Banana [SIMULATED]",
            category="soft_fruit",
            unit_weight_g=120.0,
            supplier_lead_time_hours=12.0,
            expected_sales_rate_g_per_hr=500.0,
            is_simulated=1,
        )
        db.add_all([prod_carrot, prod_beans, prod_tomato, prod_banana])
        db.flush()

        sensors = [
            Sensor(sensor_id="ESP32-SIM-01", shelf_id=shelf_1.id, product_id=prod_carrot.id, status="active", is_simulated=1),
            Sensor(sensor_id="ESP32-SIM-02", shelf_id=shelf_2.id, product_id=prod_beans.id, status="active", is_simulated=1),
            Sensor(sensor_id="ESP32-SIM-03", shelf_id=shelf_3.id, product_id=prod_tomato.id, status="active", is_simulated=1),
            Sensor(sensor_id="ESP32-SIM-04", shelf_id=shelf_4.id, product_id=prod_banana.id, status="active", is_simulated=1),
        ]
        db.add_all(sensors)
        db.flush()

        if include_readings:
            seed_ts = (datetime.now(timezone.utc) - timedelta(days=1)).replace(second=0, microsecond=0).isoformat()
            initial_readings = [
                Reading(sensor_id="ESP32-SIM-01", timestamp=seed_ts, weight_g=10000.0, is_simulated=1),
                Reading(sensor_id="ESP32-SIM-02", timestamp=seed_ts, weight_g=6000.0, is_simulated=1),
                Reading(sensor_id="ESP32-SIM-03", timestamp=seed_ts, weight_g=8000.0, is_simulated=1),
                Reading(sensor_id="ESP32-SIM-04", timestamp=seed_ts, weight_g=9000.0, is_simulated=1),
            ]
            db.add_all(initial_readings)
        db.commit()

    seed_simulated_farmers(db)
    seed_default_owner(db)

    return {
        "stores": db.query(Store).count(),
        "aisles": db.query(Aisle).count(),
        "shelves": db.query(Shelf).count(),
        "products": db.query(Product).count(),
        "sensors": db.query(Sensor).count(),
        "readings": db.query(Reading).count(),
    }


if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        counts = seed_simulated_data(session)
        print(f"Database initialized at: {DEFAULT_DB_PATH}")
        print("Table counts:", counts)
        for sensor in session.query(Sensor).order_by(Sensor.sensor_id).all():
            latest = (
                session.query(Reading)
                .filter(Reading.sensor_id == sensor.sensor_id)
                .order_by(Reading.timestamp.desc())
                .first()
            )
            est_units = round(latest.weight_g / sensor.product.unit_weight_g, 1) if latest else 0.0
            print(
                f" - {sensor.sensor_id} | {sensor.shelf.code} ({sensor.shelf.qr_rfid_tag}) | "
                f"{sensor.product.name} | weight_g={latest.weight_g if latest else None} | "
                f"est_units={est_units} | lead_time_h={sensor.product.supplier_lead_time_hours}"
            )
