# System Design — Smart Food Wastage Management System

This document describes the 3-layer architecture, database schema, and Component B processing pipeline for our software prototype (matching `Food_Wastage_Project_Proposal.pdf` Section 5 and `PROJECT_BRIEF.md`).

---

## 1. Three-Layer System Architecture (`[Prototype]` + `[Future Work]`)

```mermaid
flowchart LR
    subgraph L1["Layer 1: Sensing & Simulation"]
        SIM["Python Sensor Simulator [SIMULATED]"]
        HW["ESP32 + Load Cell + HX711 + QR/RFID [Future Work]"]
    end

    subgraph L2["Layer 2: Backend & Analytics (FastAPI + SQLite)"]
        API["FastAPI Ingestion & REST API"]
        VAL["Validation (Missing, Negative, Duplicate, Future)"]
        DB[("SQLite Database")]
        CR["Consumption-Rate & Reorder/Spoilage Engines"]
        HIST["Real Price Data (vegetables_srilanka.csv)"]
        SC["Component B: Scarcity, Season Filter & Farmer Ranking"]
    end

    subgraph L3["Layer 3: Action & Evaluation"]
        DASH["React Web Dashboard (Owner Sign-In, Stock, Alerts, SIMULATED Banner)"]
        ADV["Advisory View, Mock SMS & Printable Bulletin"]
        EVAL["Pytest Suite & Historical Backtest"]
    end

    SIM -->|"5-min weight readings (HTTP)"| API
    HW -.->|"Future MQTT/HTTPS"| API
    API --> VAL --> DB
    DB --> CR --> DB
    CR -->|"Aggregated anonymised demand [SIMULATED]"| SC
    HIST --> SC
    SC --> DB
    DB --> DASH
    DB --> ADV
    CR --> EVAL
    SC --> EVAL
```

---

## 2. Database Entity-Relationship Diagram (SQLite)

```mermaid
erDiagram
    STORES ||--o{ AISLES : contains
    AISLES ||--o{ SHELVES : contains
    SHELVES ||--o{ SENSORS : hosts
    PRODUCTS ||--o{ SENSORS : assigned_to
    SENSORS ||--o{ READINGS : emits
    SENSORS ||--o{ ALERTS : triggers
    PRODUCTS ||--o{ ALERTS : references
    FARMER_PROFILES ||--o{ CROP_ADVISORIES : receives
    CROP_ADVISORIES ||--o{ PLANTING_OUTCOMES : logs

    STORES {
        int id PK
        text name
        text location
    }
    AISLES {
        int id PK
        int store_id FK
        text name
    }
    SHELVES {
        int id PK
        int aisle_id FK
        text code
        text qr_rfid_tag UK
    }
    PRODUCTS {
        int id PK
        text name
        text category
        real unit_weight_g
        real supplier_lead_time_hours
        real expected_sales_rate_g_per_hr
        int is_simulated
    }
    SENSORS {
        text sensor_id PK
        int shelf_id FK
        int product_id FK
        text status
        int is_simulated
    }
    READINGS {
        int id PK
        text sensor_id FK
        text timestamp
        real weight_g
        int is_simulated
    }
    ALERTS {
        int id PK
        text sensor_id FK
        int product_id FK
        text alert_type
        text reason
        text projected_stockout_at
        int is_simulated
    }
    FARMER_PROFILES {
        int id PK
        text name
        text district
        real land_extent_acres
        text irrigation_type
        text past_crops
        int is_simulated
    }
    CROP_ADVISORIES {
        int id PK
        int farmer_id FK
        int rank
        text crop_name
        real scarcity_score
        text reason
        int is_simulated
    }
    PLANTING_OUTCOMES {
        int id PK
        int advisory_id FK
        text planted_crop
        real actual_yield_kg
    }
    OWNER_ACCOUNTS {
        int id PK
        text username UK
        text full_name
        text password_hash
        text role
        int is_simulated
    }
```

---

## 3. Component B Pipeline Order (Scarcity First, Then Natural-Cycle Filter)

As specified in the proposal (Section 5.2–5.3), the **Natural-Cycle Constraint Filter runs after the Scarcity Forecast Engine**: first we detect what the market is trending toward needing in 4–8 weeks, then we remove crops that cannot biologically grow in the farmer's district and season (`Maha` or `Yala`), and finally we rank 2–3 non-mandatory options per farmer.

```mermaid
flowchart TD
    P["Real Price History (Dambulla & Pettah)"] --> B["Weekly Series & Past-Only Seasonal Baseline"]
    D["Aggregated Retail Demand [SIMULATED] (Live Advisory Only)"] --> S["1. Scarcity Forecast Engine (4-8 Weeks Ahead)"]
    B --> S
    S --> F["2. Natural-Cycle Constraint Filter (District, Maha/Yala Calendar)"]
    CAL["Dept. of Agriculture Crop Calendar"] --> F
    F --> M["3. Farmer Matching & Ranking (2-3 Non-Mandatory Options)"]
    FP["Farmer Profile [SIMULATED] (Land, Irrigation, Past Crops)"] --> M
    M --> OUT["Advisory Page, Mock SMS & Printable Bulletin"]
    OUT --> FB["Planting Outcome Feedback"]
    B --> BT["Historical Backtest (Excludes SIMULATED Demand)"]
    S --> BT
```

---

## 4. Database Access Choice: SQLite via SQLAlchemy (`[Prototype]`)

For this local software prototype, data is stored in **SQLite** (`data/food_waste.db`) and accessed exclusively through **SQLAlchemy ORM** (`backend/database.py`, `backend/models.py`):

- **Why SQLite for the prototype:** Zero server setup on Windows, stores everything in one portable local file (excluded from Git via `.gitignore`), and keeps evaluation/testing fast and self-contained.
- **Why SQLAlchemy instead of raw `sqlite3` SQL:**
  1. **Easy migration to PostgreSQL later:** The research proposal (Section 5.3, Table 7) targets PostgreSQL for production cloud deployment. With SQLAlchemy, switching from SQLite to PostgreSQL requires changing the `DATABASE_URL` environment variable and adding a PostgreSQL driver (e.g., `psycopg`)—the Python table models and queries stay intact.
  2. **Built-in safety & constraints:** SQLAlchemy enforces types, foreign-key relationships, unique constraints (`(sensor_id, timestamp)`), and check constraints (`weight_g >= 0`) consistently across backends.
  3. **Clean FastAPI integration & owner auth:** `get_db()` provides per-request SQLAlchemy sessions across all endpoints, while `backend/auth.py` enforces salted `scrypt` password verification (`hashlib.scrypt` + `hmac.compare_digest`) and signed bearer tokens (`require_owner`) for store owner sessions (`OwnerLoginView.jsx`).
