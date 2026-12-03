# Viva Preparation & Honest Status Checklist (`docs/VIVA_PREP.md`)

---

## 1. Honest Checklist of What Is Finished vs. Unfinished (`[Future Work]`)

### Completed in This Software Prototype (`main`)
- **Component A (Shelf Monitoring):** SQLite + SQLAlchemy hierarchy (`Store -> Aisle -> Shelf -> Product -> Sensor -> Reading -> Alert -> OwnerAccount`), strict API validation (rejecting missing fields, negative weights, duplicate `(sensor_id, timestamp)`, future timestamps, unregistered sensors), Python 5-minute sensor simulator (`simulator/sensor_sim.py`, `SIMULATED`), restock- & gap-ignoring depletion engine (`backend/depletion.py`), human-approved reorder & spoilage-risk alerting (`backend/alerts.py`), and React dashboard (`frontend/src/App.jsx`, SVG chart).
- **Component B (Predictive Crop Advisory):** Real `vegetablesSriLanka` dataset converted cleanly without modifying raw `.rda`, `25` raw `0.00` rows marked `NaN` in `data/processed/vegetables_srilanka.csv` only (`docs/DATA_QUALITY.md`), past-only seasonal baselines (`backend/crop_advisory/baseline.py`), 0–100 4-to-8-week scarcity scoring (`scarcity.py`), DOA `Maha`/`Yala` & district constraint filter (`crop_calendar.py`) with official `doa.gov.lk` links and explicit `UNKNOWN` marks, 2–3 ranked non-mandatory farmer suggestions (`matching.py`), mock SMS bulletins, printable cooperative printout, planting outcome feedback (`POST/GET /advisory/outcomes`), and a leak-free historical backtest (`backtest.py`, `docs/EVALUATION.md`).
- **Integration, Security & Docs:** Product-level anonymised A -> B retail demand signal (`demand_signal.py`, tagged `SIMULATED`, excluded from backtest), salted `scrypt` owner authentication (`backend/auth.py` + `OwnerLoginView.jsx`), `43` passing `pytest` tests across `14` test modules (`docs/TEST_REPORT.md`), clean-copy verified `README.md`, documentation suite (`docs/`), and draft research paper (`paper/paper.md`).

### Unfinished / Out of Scope in This Software Prototype (Honest List)
1. **Physical IoT Hardware (`NOT YET BUILT`):** ESP32 microcontrollers, HX711 amplifiers, strain-gauge load cells, GSM fallback modules, and QR/RFID shelf stickers have not been fabricated or calibrated (`docs/HARDWARE_PLAN.md`).
2. **Real Retail & Field Pilot (`[Future Work]`):** No 2-week manual-vs-sensor calibration check, no 8-week live store monitoring trial, and zero real-store wastage reduction savings (`Rs. 216,000/month` benchmark) have been measured.
3. **ARIMA / Inflation-Adjusted Comparison (`[Future Work]`):** `scarcity.py` implements an explainable multi-factor rule score and was benchmarked against the Naive Seasonal Baseline (`ratio >= 1.50x`, which scored higher due to multi-year inflation). ARIMA/SARIMA fitting and inflation deflation / rolling 3-year baselines remain future work.
4. **Live External Data & Telco SMS Gateways (`[Future Work]`):** Price CSVs are static historical snapshots (`2016-08-01` to `2026-06-12`), not live HARTI/CBSL/DCS scrapers; SMS/email alerts are JSON mock payloads, not real telco carrier dispatches.
5. **Remaining Primary Verification Checks for You Before Submission:**
   - Open and verify the external literature links tagged `UNVERIFIED` in `paper/paper.md`.
   - Spot-check the 10 sampled CBSL prices in `docs/DATA_SOURCES.md` and the `2017-10-02` Pettah Retail anomalies (`docs/DATA_QUALITY.md`) against official CBSL daily PDFs.
   - Verify whether incomplete DOA English entries (`Lime`, etc.) have Sinhala/Tamil DOA calendar charts to replace `UNKNOWN`.

---

## 2. 25 Likely Viva Questions & Simple, Accurate Answers

### Architecture & System Design
1. **Q: Explain the overall goal of your system in two simple sentences.**
   **A:** Component A watches retail shelf weights in real time (simulated in Python here) to catch fast stock-outs and slow spoilage before food is wasted. Component B analyses real Sri Lankan vegetable price history and Department of Agriculture (`doa.gov.lk`) seasons to give farmers 2–3 non-mandatory planting suggestions 4–8 weeks ahead.

2. **Q: Why does Component B stay separate from real-time retail identity when reading Component A's demand signal?**
   **A:** Store names, aisle codes, shelf trays, and sensor IDs are private business data. `backend/crop_advisory/demand_signal.py` strips every identifier (`store_id`, `store_name`, `aisle`, `shelf_code`, `sensor_id`) and sends only product-level average sales speeds marked `SIMULATED`.

3. **Q: Why did you choose SQLite + SQLAlchemy instead of PostgreSQL right away?**
   **A:** SQLite requires zero database server installation on a student's Windows laptop (`data/food_waste.db`), making testing self-contained (`docs/DESIGN.md`). Using SQLAlchemy ORM rather than raw SQL lets us switch to PostgreSQL later simply by changing `DATABASE_URL`.

4. **Q: Can the system ever place an automatic supplier order or force a farmer to plant a crop?**
   **A:** Never. Both `backend/alerts.py` (reorder/spoilage alerts) and `backend/crop_advisory/matching.py` (`non_mandatory=True`) provide plain-English reasons so store owners and farmers stay in full control.

5. **Q: How is fake/simulated data kept clearly separate from real data across your repo?**
   **A:** Every simulated product, sensor, reading, alert, store, farmer profile, and A -> B demand signal carries `is_simulated=1` and a visible `SIMULATED` banner or badge in the database, API JSON, UI (`App.jsx`, `CropAdvisoryView.jsx`), and documentation.

### Component A — Shelf Monitoring & Analytics
6. **Q: Why did you build a Python simulator (`simulator/sensor_sim.py`) instead of mock frontend arrays?**
   **A:** Running a real Python simulator that posts 5-minute `POST /readings` JSON payloads tests the full FastAPI HTTP API, Pydantic validation schemas, database constraints, depletion math, and alerting rules identically to how physical ESP32 hardware will post readings later.

7. **Q: What bad inputs does `POST /readings` block, and how?**
   **A:** In `backend/app.py` and `backend/schemas.py`, it rejects missing fields (`422`), unregistered `sensor_id` (`404`), negative `weight_g` (`422` + SQL `CheckConstraint`), future timestamps more than 5 seconds ahead (`422`), and duplicate `(sensor_id, timestamp)` points (`409` + SQL `UniqueConstraint`).

8. **Q: What happens when retail staff restock a shelf tray mid-day—doesn't weight jump upward and break your depletion calculation?**
   **A:** `compute_depletion_metrics` in `backend/depletion.py` checks `if w_curr > w_prev:` and counts that interval under `restock_intervals_ignored` instead of depletion, so restocking never creates negative or skewed sales rates.

9. **Q: What real bug did your automated tests catch regarding overnight gaps, and how did you fix it?**
   **A:** As documented in `docs/TEST_REPORT.md` (Run 3), a 22-hour overnight gap between seeded readings and new readings diluted a live `420 g/hr` sales rate down to `54.4 g/hr`, hiding a reorder alert and firing a false spoilage alert. Adding `max_gap_hours = 2.0` in `backend/depletion.py` skips multi-hour offline/overnight gaps cleanly.

10. **Q: Why does `compute_depletion_metrics` return `"insufficient data"` when a sensor has only one or two readings?**
    **A:** One reading gives zero time intervals, and one short drop could just be a shopper lifting and putting back one item. Requiring `min_depleting_intervals = 2` prevents dividing noisy intervals into false alerts.

11. **Q: How does `evaluate_alerts_for_sensor` decide between `REORDER_SUGGESTION` and `SPOILAGE_RISK`, and why are soft fruits treated differently?**
    **A:** In `backend/alerts.py`, `REORDER_SUGGESTION` triggers when `hours_until_stockout <= supplier_lead_time_hours + buffer`. `SPOILAGE_RISK` triggers when observed depletion drops below `spoilage_ratio_threshold` (`0.25` default) of expected sales—raised to `0.35` (`soft_fruit_spoilage_ratio_threshold`) for `soft_fruit` (e.g., bananas) because soft fruit spoils faster.

### Data Quality & Real Sources
12. **Q: What real price dataset did you use, and why did `vegetables.srilanka.rda` have `129,232` rows instead of `62,908`?**
    **A:** We used `vegetablesSriLanka` v1.1.0 (CBSL daily vegetable prices compiled by Talagala et al.). As explained in `docs/DATA_SOURCES.md`, the package's `man/vegetables.srilanka.Rd` manual text (`62,908 rows`) was stale and not updated by the package authors when they pushed newer daily data through `2026-06-12` (`129,232` rows).

13. **Q: How did you handle `0.00` prices in the dataset?**
    **A:** We left the raw `.rda` file completely untouched, and in `backend/convert_prices.py` converted the `25` rows with `Price <= 0` (`Big Onion (Local)`, `Red Onion (Imp)`, `Red Onion (Local)` in 2017–2018) to `NaN` inside `data/processed/vegetables_srilanka.csv` only (`docs/DATA_QUALITY.md`), because `0.00` LKR/kg is a missing entry, not free vegetables.

14. **Q: Did you catch any inaccuracies in `Food_Wastage_Project_Proposal.pdf` itself?**
    **A:** Yes. The proposal text on Page 3 claimed switching to plastic crates reduces loss by `60–75%` for *every* crop in Tables 1–2, whereas the tables' own numbers show Banana improves from `26.54%` to `18.65%` (`29.7%` reduction, about `30%`) and Papaya improves by `41.8%` (`paper/paper.md`, Section 1).

### Component B — Scarcity, DOA Calendar, Matching & Backtesting
15. **Q: Why does Component B run the Natural-Cycle Constraint Filter *after* Scarcity Scoring rather than before?**
    **A:** Running scarcity scoring first (`compute_scarcity_ranking`) surfaces which crops the market is trending toward needing in 4–8 weeks across all vegetables; running `apply_natural_cycle_filter` right after cleanly removes biologically impossible crops for a farmer's district and `Maha`/`Yala` month while keeping viable candidates ordered by market need.

16. **Q: How do you guarantee zero future data leakage when computing seasonal price baselines?**
    **A:** `compute_past_only_baseline` in `backend/crop_advisory/baseline.py` uses only weeks strictly before or at `as_of_date`, and computes each week's baseline median from strictly prior calendar years (`iso_year < row.iso_year`) within `+/- 2` circular weeks (verified by `test_zero_future_data_leakage`).

17. **Q: Explain your `0–100` scarcity score formula simply.**
    **A:** `score_scarcity_for_series` in `backend/crop_advisory/scarcity.py` adds up to `40` points if today's price is higher than its seasonal norm, up to `35` points if the last 4 weeks rose faster than normal seasonal movement, and up to `25` points if the 4-to-8-week-ahead seasonal baseline tightens further—plus up to `+10` `SIMULATED` bonus points in live mode only if Component A shows fast shelf demand (`<= 100.0`).

18. **Q: Why do some crops say `UNKNOWN` in `crop_calendar.py` instead of guessing sowing months or durations?**
    **A:** Every crop rule in `backend/crop_advisory/crop_calendar.py` is linked directly to verified `doa.gov.lk` pages. Rather than making up dates for missing English fields (like `Lime` or exact `Carrot` months), marking them `UNKNOWN` keeps agronomic safety honest (`docs/DATA_SOURCES.md`).

19. **Q: How does `rank_crops_for_farmer` personalize recommendations for each farmer?**
    **A:** It takes only `VIABLE` candidates and scores them using `65%` scarcity score, up to `15` points for irrigation match (`WATER_SENSITIVE_CROPS`), `15` rotation points if the crop is not in `past_crops` (`5` if repeated), and up to `5` points for land extent suitability, returning the top 2–3 options.

20. **Q: Why did the simple Naive Seasonal Baseline beat your Scarcity Flag in `docs/EVALUATION.md`, and why did you keep the honest result?**
    **A:** Across `9,928` evaluated points, Naive (`ratio >= 1.50x`) got F1 `0.709` (Precision `0.730`, Recall `0.690`, FAR `0.275`) while our Scarcity Flag (`score >= 40`) got F1 `0.672` (Precision `0.681`, Recall `0.662`, FAR `0.334`). Multi-year inflation kept nominal prices above `1.50x` pre-2022 baselines (`51.8%` surge rate), and our trend/forward bonuses added `+282` extra false alarms. Reporting weak results honestly prevents p-hacking and identifies rolling 3-year / inflation-adjusted baselines as clear future work.

21. **Q: How do you prove Component A's `SIMULATED` sensor data cannot taint Component B's historical backtest?**
    **A:** Both structurally and via automated tests: `backend/crop_advisory/backtest.py` never imports `demand_signal` or SQLAlchemy `Session`, and `tests/test_integration_signal.py::test_backtest_module_strictly_excludes_simulated_demand_signal` verifies this programmatically.

### Security, Testing & Hardware Future Work
22. **Q: How are store owner passwords protected in `backend/auth.py`?**
    **A:** Passwords are never saved in plain text. `hash_password` generates a unique random 16-byte salt (`secrets.token_hex(16)`) and derives a key using `hashlib.scrypt` (`n=16384, r=8, p=1`), verified with constant-time `hmac.compare_digest` to block timing attacks.

23. **Q: Why do `tests/test_api.py`, `test_auth.py`, and `test_integration_signal.py` create temporary SQLite files instead of testing on `data/food_waste.db`?**
    **A:** Each test uses `tempfile.TemporaryDirectory()` and overrides FastAPI's `get_db` dependency so tests stay completely isolated, repeatable, and never corrupt the developer's local demo database.

24. **Q: If physical ESP32 + HX711 + load-cell hardware were delivered tomorrow, what would need to change in your backend?**
    **A:** No API redesign is needed (`docs/HARDWARE_PLAN.md`): register the real hardware `sensor_id` in `sensors`, post the exact JSON shape (`sensor_id`, `timestamp`, `weight_g`, `is_simulated: 0`) to `POST /readings`, bench-calibrate against reference weights, and run a 2-week parallel manual check before relying on live alerts.

25. **Q: What are the top three improvements you would prioritize next if given another 8 weeks?**
    **A:** (1) Adjust historical vegetable prices for inflation or use a rolling 3-year seasonal baseline and benchmark against SARIMA/ARIMA in `backtest.py`; (2) build and bench-calibrate ESP32 + HX711 trays for a 2-week parallel store check; and (3) integrate live CBSL/HARTI daily price feeds and carrier SMS alerts with production secrets management.
