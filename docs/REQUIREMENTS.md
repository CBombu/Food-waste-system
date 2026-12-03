# System Requirements — Smart Food Wastage Management System

Derived from `Food_Wastage_Project_Proposal.pdf` (Sections 3–6) and `PROJECT_BRIEF.md`.
Each requirement is tagged with its scope:
- **`[Prototype]`** — Built and tested in this software prototype (no physical hardware yet; simulated sensors and simulated farmers are clearly marked `SIMULATED`).
- **`[Future Work]`** — Physical hardware installation, live telco SMS/email gateways, and field pilot activities outside the software prototype.

---

## 1. Proposal Objectives Mapping

| Proposal Objective | Related Requirements | Scope |
|---|---|---|
| **Obj 1:** IoT-based shelf stock monitoring with live stock, spoilage risk, and reorder suggestions | `FR-01` to `FR-10`, `FR-22` | Software logic `[Prototype]`; physical load cells `[Future Work]` |
| **Obj 2:** Predictive crop advisory combining demand, wholesale prices, seasonal baseline, natural-cycle filter, and farmer matching | `FR-11` to `FR-19` | Price/calendar/matching `[Prototype]`; live DCS feed & field SMS `[Future Work]` |
| **Obj 3:** Pilot deployment, training, and evaluation against measured baselines | `FR-20`, `FR-21`, `FR-23`, `FR-24` | Simulation tests & backtest `[Prototype]`; 8-week retail/farmer pilot `[Future Work]` |

---

## 2. Functional Requirements

### Component A — Shelf Stock Monitoring
- **FR-01 `[Prototype]` Inventory Hierarchy:** The system shall store and manage a `Store > Aisle > Shelf > Product` hierarchy in SQLite, including each product's `unit_weight_g`, `supplier_lead_time_hours` (or days), `expected_sales_rate`, and `spoilage_priority` (e.g., higher priority for soft fruit such as banana).
- **FR-02 `[Prototype]` Sensor Registration:** Each sensor node (`sensor_id`) shall map to a shelf location and product via a location tag (`qr_rfid_tag`).
- **FR-03 `[Prototype]` Reading Ingestion API:** A FastAPI endpoint shall accept weight readings (`sensor_id`, `timestamp`, `weight_g`, and `is_simulated` flag).
- **FR-04 `[Prototype]` Reading Validation:** The ingestion API shall reject missing fields, negative weights, duplicate `(sensor_id, timestamp)` readings, and future timestamps with clear error messages.
- **FR-05 `[Prototype]` Sensor Simulator:** A Python simulator shall stand in for ESP32 + load cell nodes, transmitting readings at 5-minute intervals (with accelerated time) covering normal sales, restocking, slow sales (spoilage risk), missing readings, and bad values, all labelled `SIMULATED`.
- **FR-06 `[Prototype]` Stock-Count & Depletion Calculation:** The Consumption-Rate Engine shall convert `weight_g` into estimated unit count using `unit_weight_g`, compute depletion rate while ignoring restock upward jumps, and project stock-out time—returning `"insufficient data"` when history is too short.
- **FR-07 `[Prototype]` Reorder Suggestion (No Auto-Order):** When projected stock-out time falls within the supplier's lead time, the system shall generate a human-readable reorder suggestion with its reason and never place automatic orders.
- **FR-08 `[Prototype]` Spoilage-Risk Flag:** When observed depletion drops sharply below the product's expected sales-driven rate (configurable threshold), the system shall raise a spoilage-risk flag with its reason.
- **FR-09 `[Prototype]` Mock Alert Delivery:** Reorder suggestions and spoilage-risk flags shall be recorded and emitted as mock SMS/email alert payloads for inspection.
- **FR-10 `[Prototype]` Retail Web Dashboard:** A React (Vite) dashboard shall display live stock table (with store/aisle/shelf drill-down and aggregated store totals), depletion chart, text + icon alerts, last-updated timestamp, weekly wastage summary, and a visible `SIMULATED` banner.

### Component B — Predictive Crop Advisory
- **FR-11 `[Prototype]` Historical Wholesale & Retail Price Ingestion:** The system shall load real daily Sri Lankan vegetable prices (Dambulla & Pettah, from `vegetablesSriLanka`), keeping raw files untouched and treating `0.00` prices as suspected missing values in processed data only.
- **FR-12 `[Prototype]` Weekly Aggregation & Seasonal Baseline:** The system shall build weekly price series per vegetable and compute a multi-year seasonal baseline using only historical data available up to the evaluation date (no future leakage).
- **FR-13 `[Prototype]` Scarcity Forecast Engine (4–8 Weeks Ahead):** The system shall compute an explainable 0–100 scarcity score (`backend/crop_advisory/scarcity.py`) from recent price pressure, 4-week excess momentum, and 4-to-8-week seasonal tightening (benchmarked against a naive seasonal baseline in `backtest.py`; ARIMA-class comparison deferred to `[Future Work]`).
- **FR-14 `[Prototype]` Natural-Cycle Constraint Filter:** After computing the scarcity score, the system shall filter out crops that are not agronomically viable in the farmer's district for the upcoming Maha (Sep–Mar) or Yala (May–Aug) growing window, using verified Department of Agriculture crop calendars (marking unverified entries `UNKNOWN`).
- **FR-15 `[Prototype]` Farmer Profile & Ranking:** Using `SIMULATED` farmer profiles (district, land extent, irrigation access, past crops), the system shall produce 2 to 3 ranked, non-mandatory crop suggestions per farmer with plain-language reasons.
- **FR-16 `[Prototype]` Advisory Web View, Mock SMS & Printable Bulletin:** A farmer-facing web view shall filter advisories by district, render mock SMS text (modeled on HARTI's 6666 style) and a printable cooperative bulletin, and let users log planting outcomes (`planted_crop`, `actual_yield`).
- **FR-17 `[Prototype]` Cross-Component Demand Signal:** An anonymised, aggregated retail depletion-rate signal (`SIMULATED`) from Component A shall feed into Component B's live advisory view while remaining strictly excluded from historical backtesting.
- **FR-18 `[Future Work]` Live External Data Feeds:** Automated daily ingestion from HARTI/CBSL reports and Department of Census and Statistics (DCS) production volume records.
- **FR-19 `[Future Work]` Production Multi-Channel Delivery:** Real carrier SMS gateway integration (e.g., Mobitel 6666-style service), push notifications, and regional extension officer briefings.

### Security, Evaluation & Field Pilot
- **FR-20 `[Prototype]` Owner Authentication:** The backend and dashboard shall provide store-owner login backed by salted `scrypt` password hashes (`backend/auth.py`, `OwnerAccount` table) and signed bearer tokens (default prototype credential `owner` / `owner123` marked `SIMULATED`).
- **FR-21 `[Prototype]` Automated Unit, Integration & Scenario Tests:** `pytest` suites (`tests/`, 43 tests across 14 files) shall verify Component A ingestion validation, depletion math, restock ignoring, reorder/spoilage alerts, Component B baselines, scarcity scoring, DOA calendar filtering, farmer matching, outcome logging, anonymised A -> B signal, backtest isolation, and owner auth.
- **FR-22 `[Future Work]` Physical IoT Hardware & Calibration:** ESP32 + HX711 + load cell + GSM fallback + QR/RFID tags per shelf tray, calibrated against reference weights before and after installation.
- **FR-23 `[Prototype]` Historical Scarcity Backtest:** A time-respecting backtest script shall evaluate Component B scarcity flags against a pre-defined surge threshold and naive seasonal baseline, reporting precision, recall, and false alarms honestly in `docs/EVALUATION.md`.
- **FR-24 `[Future Work]` Live Retail & Farmer Field Pilot:** Two-week parallel manual/sensor run, 8-week live store monitoring, staff/owner/farmer training sessions, and pre/post spoilage comparison against the Sri Lankan retail benchmark (Rs. 216,000/month outlet loss).

---

## 3. Non-Functional Requirements

- **NFR-01 `[Prototype]` Honest Data & Simulation Labelling:** Real datasets shall never be fabricated or silently altered; every simulated sensor reading, farmer profile, or aggregated demand signal shall be visibly labelled `SIMULATED` in files, database records, and UI.
- **NFR-02 `[Prototype]` Explainability & Human Control:** Every reorder suggestion, spoilage flag, and crop advisory shall display its underlying reason and remain non-mandatory; humans retain final purchasing and planting decisions.
- **NFR-03 `[Prototype]` Auditability & Data Provenance:** All external dataset versions, authors, licences, download dates, and quality checks shall be documented in `docs/DATA_SOURCES.md` and `docs/DATA_QUALITY.md`.
- **NFR-04 `[Prototype]` Local Performance:** The FastAPI backend, SQLite database, simulator, and React frontend shall run smoothly on a standard Windows 16 GB RAM laptop with API responses under 1 second for pilot-scale store data.
- **NFR-05 `[Prototype]` Reproducibility & Isolation:** Python dependencies shall be pinned in `requirements.txt` inside `.venv`; `.venv`, `node_modules`, secrets, and `.env` files shall never be committed to Git.
- **NFR-06 `[Prototype]` Security & Privacy:** Passwords shall be stored only as secure hashes; retail depletion signals shared with Component B shall be anonymised and aggregated at the product level.
- **NFR-07 `[Future Work]` Hardware Reliability & Cost Target:** Field sensor nodes shall maintain < USD 10 component cost target (ESP32 + HX711 + load cell) and use GSM fallback where store Wi-Fi is unreliable.
