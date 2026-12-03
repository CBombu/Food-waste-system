# Final Project Report — Smart Food Wastage Management System (Software Prototype)

- **Project Type:** Software Prototype (`[Prototype]` complete; physical hardware & field trials scoped cleanly as `[Future Work]`)
- **Date:** `2026-12-03`
- **Repository Branch:** `main`
- **Automated Verification:** `43 passed, 1 warning in 80.38s` (`.\.venv\Scripts\pytest.exe -v`); frontend production build passed (`31 modules transformed`, `10.26s`)

---

## 1. Executive Summary

This prototype implements an end-to-end software platform linking **Component A (Retail Shelf Stock Monitoring & Spoilage/Reorder Alerts)** and **Component B (Predictive Crop Advisory for Sri Lankan Farmers)**:

- **Real Data Used:** Daily Dambulla & Pettah vegetable wholesale and retail prices (`vegetablesSriLanka`, `129,232` rows from `2016-08-01` to `2026-06-12`; `25` raw `0.00` prices converted to `NaN` in processed data only, leaving `110,373` valid positive rows) and verified Department of Agriculture (`doa.gov.lk`) crop calendars (unverified items explicitly tagged `UNKNOWN`).
- **Simulated Data Used:** All shelf sensor streams (`simulator/sensor_sim.py`), retail stores/aisles/shelves, mock SMS/email alert payloads, 5 farmer profiles, and Component A -> B aggregated retail demand signals are software-simulated and labelled **`SIMULATED`** across files, database rows, API payloads, and UI.
- **No Unfounded Claims:** Physical ESP32/HX711/load-cell/GSM hardware is **`NOT YET BUILT`** (`docs/HARDWARE_PLAN.md`), and no field trial or real-store food-waste reduction savings are claimed.

---

## 2. Key Technical Outcomes

1. **Component A (Shelf Monitoring & Alerting):** Built SQLAlchemy/SQLite inventory hierarchy, strict reading validation (rejecting missing, negative, duplicate, and future timestamps), restock- and gap-aware (`max_gap_hours=2.0`) consumption-rate calculation, human-approved reorder/spoilage alerts (`backend/alerts.py`), and a React dashboard (`frontend/src/App.jsx`) gated behind salted `scrypt` store-owner login (`backend/auth.py`).
2. **Component B (Predictive Crop Advisory & Honest Evaluation):** Built past-only weekly seasonal baselines (`baseline.py`), an explainable 0–100 4-to-8-week scarcity engine (`scarcity.py`), a post-scarcity DOA natural-cycle filter (`crop_calendar.py`), ranked 2–3 non-mandatory farmer recommendations with mock SMS and printable bulletins (`matching.py`, `CropAdvisoryView.jsx`), and planting outcome logging (`POST/GET /advisory/outcomes`).
3. **Historical Walk-Forward Backtest (`docs/EVALUATION.md`):** Evaluated `9,928` `(Item, Market, Week)` points cleanly without future leakage or `SIMULATED` data against a pre-defined `>= 1.50x` 4–8 week surge criterion. Honest result: the **Naive Seasonal Baseline (`ratio >= 1.50x`)** achieved **Precision `0.730`, Recall `0.690`, F1 `0.709`, FAR `0.275`**, outperforming our **Scarcity Flag (`score >= 40`)** (**Precision `0.681`, Recall `0.662`, F1 `0.672`, FAR `0.334`**), largely because sustained 2022–2024 price inflation kept nominal prices persistently high while trend/forward bonus terms added short-term false alarms.
4. **Anonymised Integration:** Component A sends product-level aggregated depletion signals (`demand_signal.py`) to live Component B advisories with all store/aisle/shelf/sensor IDs stripped and marked `SIMULATED`, while remaining strictly excluded from historical backtests.

---

## 3. Requirements & Verification Traceability Table

| Objective | Requirement | Implemented Feature / Module | Verification Test / Artifact | Status |
|---|---|---|---|---|
| **Obj 1:** IoT shelf monitoring & alerts | `FR-01` Inventory Hierarchy | `Store`, `Aisle`, `Shelf`, `Product` in `backend/models.py`; seeded in `backend/seed_db.py` | `tests/test_database.py` (`test_seed_is_idempotent`) | **Implemented & Passed** |
| **Obj 1** | `FR-02` Sensor Registration | `Sensor` + `Shelf.qr_rfid_tag` in `backend/models.py`, `GET /sensors` in `backend/app.py` | `tests/test_database.py`, `tests/test_api.py` | **Implemented & Passed** |
| **Obj 1** | `FR-03`, `FR-04` Reading Ingestion & Validation | `POST /readings` & `ReadingCreate` (`backend/app.py`, `backend/schemas.py`) | `tests/test_api.py` (`4` tests) | **Implemented & Passed** |
| **Obj 1** | `FR-05` Sensor Simulator (`SIMULATED`) | 5-min stepped stream (`simulator/sensor_sim.py`), normal/restock/spoilage/gaps/bad payloads | `tests/test_simulator.py` (`2` tests), `tests/test_scenarios_e2e.py` (`6` tests) | **Implemented & Passed** |
| **Obj 1** | `FR-06` Stock & Depletion Engine | `compute_depletion_metrics` in `backend/depletion.py` (restock & `>2h` gap ignore, insufficient-data guard) | `tests/test_depletion.py` (`4` tests), `tests/test_scenarios_e2e.py` | **Implemented & Passed** |
| **Obj 1** | `FR-07`, `FR-08`, `FR-09` Reorder/Spoilage & Mock SMS | `evaluate_alerts_for_sensor` (`backend/alerts.py`), `POST /analytics/alerts/evaluate`, mock SMS JSON | `tests/test_alerts.py` (`4` tests), `tests/test_scenarios_e2e.py` | **Implemented & Passed** |
| **Obj 1** | `FR-10`, `NFR-01` Retail Web Dashboard | Store>Aisle>Shelf filters, KPIs, SVG DepletionChart, Weekly Report, `SIMULATED` banner (`frontend/src/App.jsx`) | `frontend/` Vite build (`31 modules`), browser verification | **Implemented & Passed** |
| **Obj 2:** Predictive crop advisory | `FR-11`, `NFR-03` Real Price Ingestion & Quality | `backend/convert_prices.py`, `backend/check_prices.py`, `docs/DATA_SOURCES.md`, `docs/DATA_QUALITY.md` | `tests/test_baseline.py::test_real_processed_csv_smoke` | **Implemented & Passed** |
| **Obj 2** | `FR-12` Weekly Series & Past-Only Baseline | `build_weekly_series`, `compute_past_only_baseline` (`backend/crop_advisory/baseline.py`), `GET /advisory/baseline` | `tests/test_baseline.py` (`4` tests incl. zero-leakage) | **Implemented & Passed** |
| **Obj 2** | `FR-13` Scarcity Forecast Engine (4–8w) | `score_scarcity_for_series`, `compute_scarcity_ranking` (`backend/crop_advisory/scarcity.py`), `GET /advisory/scarcity` | `tests/test_scarcity.py` (`3` tests); ARIMA deferred (`[Future Work]`) | **Implemented & Passed** |
| **Obj 2** | `FR-14` DOA Natural-Cycle Filter | `apply_natural_cycle_filter` (`backend/crop_advisory/crop_calendar.py`), `GET /advisory/viable-crops`, `UNKNOWN` & `doa.gov.lk` URLs | `tests/test_crop_calendar.py` (`3` tests) | **Implemented & Passed** |
| **Obj 2** | `FR-15`, `FR-16` Farmer Matching, Mock SMS & Outcomes | `rank_crops_for_farmer` (`matching.py`), `5` `SIMULATED` farmers, `CropAdvisoryView.jsx`, printable bulletin, `POST/GET /advisory/outcomes` | `tests/test_matching.py` (`2` tests), `tests/test_outcomes.py` (`2` tests) | **Implemented & Passed** |
| **Obj 2 / Integration** | `FR-17`, `NFR-06` Anonymised A -> B Signal | `compute_anonymised_demand_signals` (`demand_signal.py`), `GET /advisory/demand-signal`, UI card, backtest exclusion | `tests/test_integration_signal.py` (`3` tests) | **Implemented & Passed** |
| **Security & Docs** | `FR-20`, `NFR-05`, `NFR-06` Owner Auth & Setup | Salted `scrypt` hashing (`backend/auth.py`), `OwnerAccount`, `/auth/*`, `OwnerLoginView.jsx`, `README.md` | `tests/test_auth.py` (`2` tests) | **Implemented & Passed** |
| **Obj 3:** Evaluation | `FR-21`, `FR-23`, `NFR-02` Tests & Honest Backtest | `backend/crop_advisory/backtest.py`, `docs/EVALUATION.md`, `docs/TEST_REPORT.md` | `tests/test_backtest.py` (`2` tests); `43/43` `pytest` passed | **Implemented & Evaluated Honestly** |
| **Obj 1 / 2 / 3** | `FR-18`, `FR-19`, `FR-22`, `FR-24`, `NFR-07` Hardware & Pilot | Planned ESP32 + HX711 + Load Cell + GSM (`docs/HARDWARE_PLAN.md`), live feeds & 8-week pilot (`docs/TRAINING_GUIDE.md`) | Marked `NOT YET BUILT` / `[Future Work]` (out of software scope) | **Deferred — Future Work** |
