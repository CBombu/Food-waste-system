# System Test Report (`pytest` & Frontend Build)

- **Component A Milestone Date:** `2026-12-03` (`component-a-shelf-monitoring`)
- **Full-System Milestone Date:** `2026-12-03` (`main`, commit `97f4b8d`)
- **Command:** `.\.venv\Scripts\pytest.exe -v`
- **Environment:** Windows 11, Python `3.11.9`, `pytest 9.2.0`, Node `v22.14.0` (all sensor/farmer/owner data `SIMULATED`; isolated temporary SQLite databases per test; real `data/processed/vegetables_srilanka.csv` used read-only where noted)

---

## 1. Summary of Actual Test Runs (Including Failures Found & Fixed)

| Run | Result | Duration | What Happened |
|---|---|---:|---|
| **Run 1** | `1 failed, 20 passed, 1 warning` | `11.90s` | `test_scenario_normal_sales_well_above_lead_time` failed (`assert 1 == 0` on `restock_intervals_ignored`) because starting the test at `12,000 g` above the seeded `10,000 g` baseline created an artificial upward jump. |
| **Run 2** | `4 failed, 17 passed, 1 warning` | `11.85s` | Exposed a real timestamp-collision bug: `backend/seed_db.py` hardcoded `"2026-12-03T08:00:00+00:00"`, which collided (`409 Conflict`) with `simulator/sensor_sim.py` when `steps=12` / `steps=24` ran near `09:00 UTC`. Fixed by seeding `now - 1 day` (`include_readings=True` default, `False` for isolated E2E scenarios). |
| **Run 3** | `1 failed, 20 passed, 1 warning` | `12.08s` | `TestAlertAPI.test_evaluate_flags_slow_banana_and_reorder_carrot` failed: the 22-hour gap from the day-old seeded reading diluted the live 2-hour sales rate (`54.4 g/hr` instead of `420 g/hr`), falsely flagging `SPOILAGE_RISK` and hiding `REORDER_SUGGESTION`. Fixed in `backend/depletion.py` by adding `max_gap_hours = 2.0` to ignore multi-hour offline/overnight gaps. |
| **Run 4 (Final)** | **`22 passed, 1 warning`** | **`11.72s`** | All 22 tests passed across database, API validation, simulator, depletion math, alerts, and end-to-end `SIMULATED` scenarios. |

*Note on the 1 warning:* `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` (non-blocking library deprecation notice from `fastapi.testclient`).

---

## 2. Final Run Verbatim Output (`22 passed, 1 warning`)

```

---

## 3. Full-System Verification Run (`43 passed, 1 warning` on `main`)

After completing Component A, Component B, anonymised A -> B signal integration, and hashed-password owner login on `main`, the complete test suite across all 14 test files passed:

- **Backend `pytest` suite (`.\.venv\Scripts\pytest.exe -v`):** **`43 passed, 1 warning in 80.38s (0:01:20)`**
- **Frontend Vite production build (`Set-Location frontend; npm run build`):** **`31 modules transformed`, built in `10.26s`**

| Test File | Tests | What It Verifies |
|---|---:|---|
| `tests/test_alerts.py` | 4 | Insufficient-data guard, reorder inside lead time, spoilage threshold alerts, `/analytics/alerts/evaluate` |
| `tests/test_api.py` | 4 | `/health`, `/products`, `/readings` valid ingestion & 422/404/409 validation rejections |
| `tests/test_auth.py` | 2 | Salted `scrypt` password hashing (never plaintext), `401` on invalid/missing auth, `/auth/login`, `/auth/me`, `/owner/summary`, `/auth/register` |
| `tests/test_backtest.py` | 2 | Exact classification metrics & leak-free walk-forward backtest on multi-year series |
| `tests/test_baseline.py` | 4 | Real CSV smoke check, weekly median aggregation, past-only baseline, zero future leakage, `/advisory/baseline` |
| `tests/test_crop_calendar.py` | 3 | Official `doa.gov.lk` source domain check, district/month DOA viability filter order, `/advisory/viable-crops` |
| `tests/test_database.py` | 2 | Idempotent seeding and SQLite `CheckConstraint` / `UniqueConstraint` enforcement |
| `tests/test_depletion.py` | 4 | Overnight gap (`> 2h`) ignoring, insufficient-data handling, restock exclusion, `/analytics/stock` |
| `tests/test_integration_signal.py` | 3 | Strip store/shelf/sensor IDs (`SIMULATED` label), live scarcity boost, and strict exclusion of demand signals from `backtest.py` |
| `tests/test_matching.py` | 2 | Ranked 2–3 non-mandatory farmer crop suggestions, rotation bonus, mock SMS text, `/advisory/farmers` |
| `tests/test_outcomes.py` | 2 | Planting outcome creation/listing (`POST/GET /advisory/outcomes`) and bad-input rejection |
| `tests/test_scarcity.py` | 3 | Surging vs. calm scarcity ranking, zero future leakage, `/advisory/scarcity` |
| `tests/test_scenarios_e2e.py` | 6 | 6 full end-to-end `SIMULATED` scenarios (normal, reorder, restock, spoilage, gaps, bad payloads) |
| `tests/test_simulator.py` | 2 | 5-minute simulated sensor stream generation and API ingestion/rejection |
| **Total** | **43** | **All 43 passed (`0` failed)** |text
============================= test session starts =============================
platform win32 -- Python 3.11.9, pytest-9.2.0, pluggy-1.7.0 -- D:\sliit\intern\food-waste-system\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: D:\sliit\intern\food-waste-system
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 22 items

tests/test_alerts.py::TestAlertDecisionEngine::test_insufficient_data_produces_no_false_alerts PASSED [  4%]
tests/test_alerts.py::TestAlertDecisionEngine::test_reorder_suggestion_within_lead_time PASSED [  9%]
tests/test_alerts.py::TestAlertDecisionEngine::test_spoilage_risk_with_configurable_threshold PASSED [ 13%]
tests/test_alerts.py::TestAlertAPI::test_evaluate_flags_slow_banana_and_reorder_carrot PASSED [ 18%]
tests/test_api.py::TestShelfMonitoringAPI::test_accepts_valid_reading PASSED [ 22%]
tests/test_api.py::TestShelfMonitoringAPI::test_docs_and_health PASSED   [ 27%]
tests/test_api.py::TestShelfMonitoringAPI::test_register_and_list_product PASSED [ 31%]
tests/test_api.py::TestShelfMonitoringAPI::test_rejects_missing_negative_duplicate_future_and_unknown PASSED [ 36%]
tests/test_database.py::TestDatabaseSchemaAndSeed::test_rejects_negative_weight_and_duplicate_reading PASSED [ 40%]
tests/test_database.py::TestDatabaseSchemaAndSeed::test_seed_is_idempotent PASSED [ 45%]
tests/test_depletion.py::TestDepletionEngine::test_ignores_long_overnight_gap PASSED [ 50%]
tests/test_depletion.py::TestDepletionEngine::test_insufficient_data_cases PASSED [ 54%]
tests/test_depletion.py::TestDepletionEngine::test_worked_hand_calculated_example_with_restock PASSED [ 59%]
tests/test_depletion.py::TestDepletionAPI::test_stock_endpoints_with_simulated_stream PASSED [ 63%]
tests/test_scenarios_e2e.py::test_scenario_normal_sales_well_above_lead_time PASSED [ 68%]
tests/test_scenarios_e2e.py::test_scenario_normal_sales_triggers_reorder_inside_lead_time PASSED [ 72%]
tests/test_scenarios_e2e.py::test_scenario_restock_is_ignored_in_depletion_rate PASSED [ 77%]
tests/test_scenarios_e2e.py::test_scenario_slow_sales_flags_spoilage_risk PASSED [ 81%]
tests/test_scenarios_e2e.py::test_scenario_missing_readings_handles_gaps_and_insufficient_data PASSED [ 86%]
tests/test_scenarios_e2e.py::test_scenario_bad_values_are_all_rejected PASSED [ 90%]
tests/test_simulator.py::TestSensorSimulator::test_build_all_scenarios_contains_expected_patterns PASSED [ 95%]
tests/test_simulator.py::TestSensorSimulator::test_run_simulation_stores_valid_and_rejects_bad_values PASSED [100%]

============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  D:\sliit\intern\food-waste-system\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================= 22 passed, 1 warning in 11.72s ========================
```

---

## 3. Full-System Verification Run (`43 passed, 1 warning` on `main`)

After completing Component A, Component B, anonymised A -> B signal integration, and hashed-password owner login on `main`, the complete test suite across all 14 test files passed:

- **Backend `pytest` suite (`.\.venv\Scripts\pytest.exe -v`):** **`43 passed, 1 warning in 80.38s (0:01:20)`**
- **Frontend Vite production build (`Set-Location frontend; npm run build`):** **`31 modules transformed`, built in `10.26s`**

| Test File | Tests | What It Verifies |
|---|---:|---|
| `tests/test_alerts.py` | 4 | Insufficient-data guard, reorder inside lead time, spoilage threshold alerts, `/analytics/alerts/evaluate` |
| `tests/test_api.py` | 4 | `/health`, `/products`, `/readings` valid ingestion & 422/404/409 validation rejections |
| `tests/test_auth.py` | 2 | Salted `scrypt` password hashing (never plaintext), `401` on invalid/missing auth, `/auth/login`, `/auth/me`, `/owner/summary`, `/auth/register` |
| `tests/test_backtest.py` | 2 | Exact classification metrics & leak-free walk-forward backtest on multi-year series |
| `tests/test_baseline.py` | 4 | Real CSV smoke check, weekly median aggregation, past-only baseline, zero future leakage, `/advisory/baseline` |
| `tests/test_crop_calendar.py` | 3 | Official `doa.gov.lk` source domain check, district/month DOA viability filter order, `/advisory/viable-crops` |
| `tests/test_database.py` | 2 | Idempotent seeding and SQLite `CheckConstraint` / `UniqueConstraint` enforcement |
| `tests/test_depletion.py` | 4 | Overnight gap (`> 2h`) ignoring, insufficient-data handling, restock exclusion, `/analytics/stock` |
| `tests/test_integration_signal.py` | 3 | Strip store/shelf/sensor IDs (`SIMULATED` label), live scarcity boost, and strict exclusion of demand signals from `backtest.py` |
| `tests/test_matching.py` | 2 | Ranked 2–3 non-mandatory farmer crop suggestions, rotation bonus, mock SMS text, `/advisory/farmers` |
| `tests/test_outcomes.py` | 2 | Planting outcome creation/listing (`POST/GET /advisory/outcomes`) and bad-input rejection |
| `tests/test_scarcity.py` | 3 | Surging vs. calm scarcity ranking, zero future leakage, `/advisory/scarcity` |
| `tests/test_scenarios_e2e.py` | 6 | 6 full end-to-end `SIMULATED` scenarios (normal, reorder, restock, spoilage, gaps, bad payloads) |
| `tests/test_simulator.py` | 2 | 5-minute simulated sensor stream generation and API ingestion/rejection |
| **Total** | **43** | **All 43 passed (`0` failed)** |
