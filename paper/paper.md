# Smart Food Wastage Management System: Software Prototype for Shelf Stock Monitoring and Predictive Crop Advisory in Sri Lanka

> **Research Scope & Honesty Notice:** This draft describes a **working software prototype** built on **real Sri Lankan vegetable price datasets** (`vegetablesSriLanka`, 2016–2026) and **official Department of Agriculture (`doa.gov.lk`) crop calendars**, paired with **software-simulated (`SIMULATED`) retail shelf sensors and farmer profiles**. Physical IoT hardware (ESP32, load cells, HX711, GSM) is **`NOT YET BUILT`** (`docs/HARDWARE_PLAN.md`), and **no field pilot or real-world waste-reduction measurement has been conducted**.

---

## Abstract

Post-harvest and retail-level vegetable and fruit losses, combined with sharp seasonal gluts and scarcity price spikes, represent a major operational and economic challenge across Sri Lanka's fragmented agricultural supply chains. This paper presents the design, software prototype implementation, and empirical evaluation of a **Smart Food Wastage Management System** linking two components: **(1) Component A**, a shelf weight monitoring, consumption-rate analytics, and human-approved reorder/spoilage alerting service; and **(2) Component B**, a predictive crop advisory pipeline that scores 4-to-8-week market scarcity using strictly past-only seasonal baselines before filtering options through official Department of Agriculture (`doa.gov.lk`) district and Maha/Yala growing-cycle constraints. An anonymised, product-level retail depletion signal (`SIMULATED`) links Component A to live Component B advisories while stripping store and shelf identifiers and remaining strictly excluded from historical backtesting. The implemented prototype passes all **43 automated `pytest` tests** across 14 test suites (`docs/TEST_REPORT.md`) and a React (Vite) production build gated by salted `scrypt` owner authentication. Walk-forward historical backtesting on **9,928** `(Item, Market, Week)` observations from Dambulla and Pettah wholesale series (`2016-08-01` to `2026-06-12`) demonstrates zero future data leakage, while honestly finding that a **Naive Seasonal Baseline (`ratio >= 1.50x`: Precision `0.730`, Recall `0.690`, F1 `0.709`, False Alarm Rate `0.275`)** outperformed the multi-factor **Scarcity Flag (`score >= 40`: Precision `0.681`, Recall `0.662`, F1 `0.672`, False Alarm Rate `0.334`)**, largely due to multi-year nominal price inflation and short-term trend noise (`docs/EVALUATION.md`). Hardware deployment, live store trials, and measured waste-reduction evaluation remain planned future work.

---

## 1. Introduction

Sri Lanka's fresh produce sector relies heavily on smallholder farms cultivating small plots across 25 districts under a bimodal monsoon calendar—the **Maha** season (September–March) and the **Yala** season (May–August) (`Food_Wastage_Project_Proposal.pdf`, Section 1). Across this supply chain, limited real-time visibility contributes to two coupled failures:

1. **Physical spoilage and uncoordinated retail replenishment:** When store managers rely on periodic manual counts instead of continuous stock velocity, fast-moving shelves run empty unexpectedly while slow-moving perishables (especially soft fruits such as bananas) spoil before markdown interventions occur. Secondary supermarket audits in the Colombo Metropolitan Area reported in our project proposal estimate vegetables (`46%`) and fruit (`40%`) at `86%` of supermarket organic waste by volume (`Kumara et al., 2018`, `[UNVERIFIED]`).
2. **Seasonal gluts and scarcity price spikes:** Limited international trade for most domestic vegetables causes weather disruptions and overlapping harvest peaks to create steep price swings (`Food_Wastage_Project_Proposal.pdf`, Section 2.4). In our cleaned real price dataset (`docs/DATA_QUALITY.md`), nominal prices in `vegetables_srilanka.csv` reached `2,100.0` LKR/kg for `Carrot` (January 2024) and `2,500.0` LKR/kg for `Lime` (October 2025).

**Verification of Proposal Figures Against Source Tables:** Careful auditing of `Food_Wastage_Project_Proposal.pdf` revealed a discrepancy in the proposal narrative that we correct here for scientific accuracy:
- On Page 3 of the proposal, the narrative states that *"every crop in the tables above loses 60–75% less weight purely by switching from polysack bags to crates or corrugated board."*
- Checking the proposal's own **Table 1 and Table 2** (Page 2, citing `Wasala et al., NIPHM, 2025`, `[UNVERIFIED]`), relative reductions from "Current 2023 Loss (%)" to "Improved Chain (%)" vary widely by crop rather than uniformly reaching 60–75%: **Banana** drops from `26.54%` to `18.65%` (**`29.7%`** relative reduction—about `30%`, not `60–75%`), **Papaya** drops from `19.58%` to `11.40%` (**`41.8%`**), **Mukunuwenna** drops from `12.46%` to `6.84%` (**`45.1%`**), **Long Bean** drops from `20.36%` to `9.38%` (**`53.9%`**), and **Tomato** drops from `15.93%` to `7.31%` (**`54.1%`**), whereas crops such as **Green Chilli** (`74.7%`), **Okra** (`74.6%`), and **Snap Bean** (`73.5%`) do fall inside `60–75%`. This empirical table pattern reinforces treating soft fruit (such as banana) as a high-spoilage-priority monitoring category.

Because physical sensor fabrication and field trials lie beyond our software-prototype phase, the objective of this work is to **build, test, and honestly evaluate the end-to-end software architecture**—using real Sri Lankan wholesale/retail market data and official `doa.gov.lk` crop calendars alongside clearly labelled `SIMULATED` sensor streams and farmer profiles—while isolating all unbuilt hardware cleanly as future work.

---

## 2. Related Work

Relevant prior work spans three themes documented in our proposal (`Food_Wastage_Project_Proposal.pdf`, Sections 2 and 5) and data inventory (`docs/DATA_SOURCES.md`):

1. **Sri Lankan Post-Harvest & Retail Waste Studies:** Empirical measurements across major supply routes by the National Institute of Post Harvest Management (NIPHM) (`Wasala et al., 2025`, `[UNVERIFIED]`; `Rajapaksha et al., 2021`, `[UNVERIFIED]`) establish transport packaging (76% average polysack usage for vegetables vs. 46–53% crate usage for fruits) as a major driver of weight loss before retail. Downstream Colombo supermarket audits (`Kumara et al., 2018`, `[UNVERIFIED]`), wholesale market audits (`FAO/IWMI/RUAF, 2018`, `[UNVERIFIED]`), municipal waste analyses (`IWMI & FAO, 2020`, `[UNVERIFIED]`), and UNEP household waste estimates (`UNEP, 2021`, `[UNVERIFIED]`) motivate tracking produce continuously at retail and wholesale bottlenecks.
2. **Low-Cost Shelf Sensing & Agro-Advisory Systems:** Low-cost microcontroller load-cell architectures (ESP32 paired with HX711 24-bit ADCs) provide continuous weight streams suitable for automated shelf inventory estimation (`docs/HARDWARE_PLAN.md`, `NOT YET BUILT`). On the farmer advisory side, low-bandwidth Sri Lankan price dissemination—such as HARTI's Mobitel `"6666"` Agri Price Information service (`Food_Wastage_Project_Proposal.pdf`, Section 5.2, `[UNVERIFIED]`)—demonstrates the value of concise SMS summaries alongside official Department of Agriculture HORDI/NAICC agro-climatic calendars (`https://doa.gov.lk/naicc-publications-crop-calender/`).
3. **Sri Lankan Vegetable Price Datasets:** Reproducible historical price data compiled from Central Bank of Sri Lanka (CBSL) Daily Price Reports is packaged in `vegetablesSriLanka` v1.1.0 (`Talagala et al., 2026`; GitHub commit `7e0e41df`, `docs/DATA_SOURCES.md`), enabling leak-free seasonal baseline and walk-forward backtesting research.

---

## 3. Methodology

The software architecture follows a **three-layer modular design** (`docs/DESIGN.md`) grounded in two principles: (1) trigger decisions from continuous data rather than periodic manual counts, and (2) constrain every farm suggestion to agronomically viable crop windows (`Maha` / `Yala` and district suitability).

### 3.1 Component A: Shelf Weight Monitoring, Depletion Engine & Alerts
- **Inventory Hierarchy:** Models a relational hierarchy `Store -> Aisle -> Shelf -> Product -> Sensor -> Reading` (`backend/models.py`), binding each `sensor_id` via `Shelf.qr_rfid_tag` and storing `unit_weight_g`, `supplier_lead_time_hours`, `expected_sales_rate_g_per_hr`, and `category` (e.g., `"soft_fruit"` for higher spoilage sensitivity).
- **Ingestion Validation:** Rejects unregistered sensors (`404`), negative weights (`422` + SQL `CheckConstraint`), duplicate `(sensor_id, timestamp)` points (`409` + SQL `UniqueConstraint`), and future timestamps (`> now + 5s`).
- **Consumption-Rate Engine (`backend/depletion.py`):** Converts latest weight into estimated units (`weight_g / unit_weight_g`), ignores upward restock intervals (`w_curr > w_prev`), and skips offline or overnight gaps (`dt_hours > max_gap_hours`, default `2.0` hours) so zero-activity hours do not dilute active sales velocity. Requires at least `min_depleting_intervals = 2`, otherwise returns `"insufficient data"`.
- **Decision Rules (`backend/alerts.py`):** Raises `REORDER_SUGGESTION` when `hours_until_stockout <= supplier_lead_time_hours + buffer`, and raises `SPOILAGE_RISK` when `depletion_rate < ratio_threshold * expected_sales_rate_g_per_hr` (default `0.40` overall, stricter `0.60` for `soft_fruit`). All alerts emit human-readable reasons and mock SMS/email JSON payloads and **never place automatic orders**.

### 3.2 Component B: Predictive Crop Advisory Pipeline
Component B operates in strict pipeline order (`docs/DESIGN.md`, Section 3):
1. **Weekly Series & Past-Only Seasonal Baseline (`backend/crop_advisory/baseline.py`):** Aggregates valid positive daily LKR/kg prices into `(Item, Market, Type, ISO Week)` medians using `pandas`. For decision week `t`, seasonal baselines use the median, `Q25`, and `Q75` across strictly prior calendar years (`iso_year < t.year`) within `+/- 2` circular weeks (requiring `prior_years_count >= 2`).
2. **Scarcity Forecast Engine (`backend/crop_advisory/scarcity.py`):** Computes a transparent `0–100` score summing: current price pressure above seasonal norm (up to `40` pts), 4-week excess momentum above seasonal slope (up to `35` pts), and expected 4-to-8-week seasonal tightening (up to `25` pts).
3. **Natural-Cycle Constraint Filter (`backend/crop_advisory/crop_calendar.py`):** Applied **after** scarcity scoring, checking each candidate against verified DOA rules (`doa.gov.lk`) for district and target month, tagging items as `VIABLE`, `NOT_VIABLE`, or `UNKNOWN` (when DOA English publications lack explicit bounds).
4. **Farmer Matching & Feedback Loop (`backend/crop_advisory/matching.py`):** Combines `SIMULATED` farmer profiles (district, land extent, irrigation type, past crops for crop-rotation preference) to produce 2–3 ranked, **non-mandatory** (`non_mandatory=True`) suggestions with plain-language reasons, mock 160-char SMS text, printable cooperative bulletins, and planting outcome logging (`PlantingOutcome`).

### 3.3 Anonymised Integration & Backtest Isolation
`backend/crop_advisory/demand_signal.py` aggregates active Component A depletion rates per normalized produce item (`item`, `sensor_count`, `avg_depletion_rate_g_per_hr`, `demand_ratio`, `demand_boost_pts` up to `+10.0`), stripping all `store_id`, `store_name`, `aisle`, `shelf_code`, and `sensor_id` metadata and labelling outputs `SIMULATED` (`is_simulated=1`). In live API responses (`GET /advisory/scarcity`, `GET /advisory/farmers/{id}/recommendations`), this boost adjusts live scores (`<= 100.0`). Critically, `backend/crop_advisory/backtest.py` **does not import or access** `demand_signal` or database sessions, guaranteeing zero `SIMULATED` contamination of historical evaluations.

### 3.4 Store Owner Authentication
`backend/auth.py` hashes owner passwords using `hashlib.scrypt` (`n=16384, r=8, p=1`) with per-user 16-byte random salts (`scrypt$salt$digest`), verifies credentials in constant time (`hmac.compare_digest`), and issues short-lived HMAC-SHA256 signed bearer tokens validated by `require_owner`.

---

## 4. Implementation

All prototype software runs locally on Windows 11 (`Python 3.11.9`, `Node v22.14.0`) with zero external cloud services (`README.md`):

- **Backend API (`backend/app.py`):** FastAPI service exposing `POST /auth/login`, `POST /auth/register`, `GET /auth/me`, `GET /owner/summary`, `/products`, `/sensors`, `/readings`, `/analytics/stock`, `/analytics/alerts`, `/analytics/alerts/evaluate`, `/analytics/weekly-report`, `/advisory/baseline`, `/advisory/demand-signal`, `/advisory/scarcity`, `/advisory/viable-crops`, `/advisory/farmers`, `/advisory/farmers/{farmer_id}/recommendations`, and `/advisory/outcomes`.
- **Database (`backend/database.py`, `backend/seed_db.py`):** SQLite via SQLAlchemy ORM (designed for drop-in PostgreSQL migration later), seeding 1 `SIMULATED` store (`Colombo Pilot Mart [SIMULATED]`), 4 shelves/sensors, 4 produce items, 5 `SIMULATED` farmers across Badulla, Nuwara Eliya, Matale, Anuradhapura, and Hambantota, and the default `owner` account.
- **Sensor Simulator (`simulator/sensor_sim.py`):** Generates deterministic 5-minute `SIMULATED` sensor streams spanning normal sales, reorder crossing, restock jump filtering, slow-sales spoilage risk, overnight offline gaps, and bad-payload rejection checks.
- **Frontend (`frontend/src/`):** React (Vite) single-page application featuring `OwnerLoginView.jsx`, a persistent `SIMULATED DATA` top banner, Shelf Monitoring (`App.jsx` + `DepletionChart.jsx` SVG plot), and Crop Advisory (`CropAdvisoryView.jsx` with district/farmer/month filters, printable bulletin CSS, anonymised A -> B retail signal table, DOA calendar table, and outcome logging form).

Hardware integration (ESP32, load cells, HX711, GSM fallback) is documented separately in `docs/HARDWARE_PLAN.md` and flagged **`NOT YET BUILT`**.

---

## 5. Evaluation

All metrics reported below come exclusively from executed scripts and tests recorded in `docs/DATA_QUALITY.md`, `docs/TEST_REPORT.md`, and `docs/EVALUATION.md`.

### 5.1 Real Dataset Quality Audit (`docs/DATA_QUALITY.md`)
- Raw archive: `vegetables.srilanka.rda` (`129,232` rows across `2,304` dates from `2016-08-01` to `2026-06-12`, 15 vegetables, Dambulla & Pettah, Retail & Wholesale; `0` duplicate keys).
- Cleaning policy: Raw file kept completely untouched; `25` rows containing `Price = 0.00` (all in 2017–2018 onion series) were converted to `NaN` in `data/processed/vegetables_srilanka.csv` only, yielding **`18,859`** missing rows and **`110,373`** valid positive rows (`1.94` to `2,500.00` LKR/kg; median `160.00` LKR/kg).
- Documented anomalies flagged as unverified: suspected `2017-10-02` Pettah Retail low-price anomalies (`1.94–10.53` LKR/kg) and `3,313` statistical IQR upper-fence values require CBSL spot verification before clinical/policy reliance.

### 5.2 Automated Functional & Integration Tests (`docs/TEST_REPORT.md`)
- During initial Component A scenario verification, automated tests caught three concrete implementation defects that were fixed and regression-tested: (1) a synthetic test starting above seeded weight created an artificial restock jump, (2) hardcoded seed timestamps collided (`409 Conflict`) with current-day simulator runs (resolved by seeding `now - 1 day`), and (3) a 22-hour seed-to-simulator gap diluted active depletion velocity (resolved via `max_gap_hours = 2.0`).
- On `main` (`97f4b8d`), all **`43` `pytest` tests across `14` test modules pass** (`43 passed, 1 warning in 80.38s` — non-blocking `StarletteDeprecationWarning` from `TestClient`), verifying validation guards, depletion math, alerts, baselines, zero future leakage, DOA calendar links, farmer matching, outcome logging, anonymisation and backtest isolation of the `SIMULATED` demand signal, and salted `scrypt` authentication. The frontend Vite build passes (`31 modules transformed`, `10.26s`).

### 5.3 Walk-Forward Historical Backtest (`docs/EVALUATION.md`)
- **Pre-defined experimental protocol (zero `SIMULATED` data):** At every weekly decision point `t` with `prior_years_count >= 2`, models received strictly `week_start <= t`. An actual surge in `[t + 4w, t + 8w]` was defined *a priori* as median realised wholesale price `>= 1.50x` (`+50%`) of the historical seasonal baseline known at `t`. Evaluated **`9,928`** `(Item, Market, Week)` points (`5,147` actual surge weeks, `4,781` non-surge weeks).

| Model | TP | FP | FN | TN | Precision | Recall | F1 | False Alarm Rate (`FP/(FP+TN)`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Scarcity Flag (`score >= 40`)** | 3,409 | 1,596 | 1,738 | 3,185 | `0.681` | `0.662` | `0.672` | `0.334` |
| **Naive Seasonal Baseline (`ratio >= 1.50x`)** | 3,551 | 1,314 | 1,596 | 3,467 | **`0.730`** | **`0.690`** | **`0.709`** | **`0.275`** |

- **Honest Interpretation:** Overall, the simple **Naive Seasonal Baseline outperformed our prototype Scarcity Flag** across all four metrics (`F1 = 0.709` vs. `0.672`). Multi-year nominal inflation in Sri Lanka (especially 2022–2024 vs. 2016–2021 baselines) kept nominal prices persistently above `1.50x` unadjusted multi-year medians (`51.8%` surge base rate), favouring level-based persistence over slope-sensitive rules, while short-term trend and forward-tightening terms triggered `+282` extra false positives on temporary bounces. Per-crop performance was strongest for `Potato (Local)` (Scarcity Precision `0.8449`, Recall `0.7973`) and `Big Onion (Local)` (Scarcity Precision `0.8375`, limited to `162` weeks), and weakest for `Potato (Imp)` (Precision `0.3922`, Recall `0.3828`, driven by import/tariff dynamics rather than domestic seasonality) and `Tomato` (False Alarm Rate `0.5137`).

---

## 6. Limitations

1. **Simulation Only for Sensing & Farm Profiles:** Retail shelf weight data, store counts, SMS notifications, and 5 farmer profiles are software-simulated (`SIMULATED`). No real load-cell noise, hardware drift, or farmer uptake rates were measured.
2. **Unadjusted Nominal Price Inflation Bias:** Comparing 2022–2026 nominal LKR prices against all prior years back to 2016 caused inflation to dominate seasonal anomalies in the backtest, motivating inflation adjustment or rolling 3-year baselines.
3. **Partial DOA Calendar Coverage (`UNKNOWN` Entries):** Several crops (`Carrot`, `Brinjal`, `Cabbage` sowing months; `Tomato`, `Green Chilli`, onion harvest durations; `Lime` calendar) lacked explicit values on inspected English `doa.gov.lk` pages and remain conservatively flagged `UNKNOWN`.
4. **Unverified Historical Price Edge Cases:** The `2017-10-02` Pettah Retail low-price anomalies and `3,313` IQR high-value points in `vegetables_srilanka.csv` have not yet been audited against printed CBSL reports (`docs/DATA_SOURCES.md`).
5. **No ARIMA Comparison Fitted Yet:** While `FR-13` and Table 7 of the proposal identify ARIMA-class baselines as optional comparisons, the current prototype implements and benchmarks the transparent rule-based scarcity score against the naive seasonal ratio.
6. **Prototype Security Scope:** Owner authentication uses a local development default secret when `FOOD_WASTE_AUTH_SECRET` is unset and seeds a demonstration account (`owner`/`owner123`) intended strictly for local testing.

---

## 7. Conclusion and Future Work

This work delivers a verified, beginner-transparent **software prototype** unifying Component A retail shelf analytics and Component B agro-climatic market advisories, backed by `43` passing tests, clean documentation, and an honest `9,928`-point historical backtest that exposes inflation bias and naive-baseline strength rather than concealing weak metrics.

Planned **Future Work** proceeds in four evidence-based steps:
1. **Backtest & Forecasting Refinement:** Re-evaluate Component B using rolling 3-year windows or inflation-deflated price series, benchmark SARIMA/ARIMA and gradient-boosted baselines against the naive seasonal baseline, and incorporate DCS production extent series.
2. **Physical Hardware Prototyping (`docs/HARDWARE_PLAN.md`):** Assemble and bench-calibrate ESP32 + HX711 + load-cell + GSM shelf units (< USD 10 component target), verify drift bounds over 24 hours, and validate readings in a 2-week parallel manual-vs-sensor check.
3. **Production Feeds & Auth Hardening:** Connect live CBSL/HARTI and DCS pipelines, replace mock SMS/email payloads with carrier SMS gateways, and enforce environment-injected signing secrets with role-based password rotation.
4. **Supervised Field Pilot:** Execute training (`docs/TRAINING_GUIDE.md`) and an 8-week retail + farmer field pilot against measured pre-pilot wastage baselines (`docs/REQUIREMENTS.md`, `FR-24`).

---

## References

*Links marked **`UNVERIFIED`** were carried over from `Food_Wastage_Project_Proposal.pdf` or external catalogs and must be opened and verified by the author before final academic submission. Links checked locally during dataset/calendar verification in `docs/DATA_SOURCES.md` are noted accordingly.*

1. Talagala, T. S., Jayarathne, T., & Talagala, P. D. (2026). *vegetablesSriLanka: Daily Vegetable Prices of Sri Lanka* (v1.1.0, GitHub commit `7e0e41dfb392be984e0837eed3165a6bb3c6d7e0`). URL: https://github.com/thiyangt/vegetablesSriLanka | CRAN DOI: https://doi.org/10.32614/CRAN.package.vegetablesSriLanka *(Inspected locally in `docs/DATA_SOURCES.md`; CBSL spot-check still pending — **UNVERIFIED** against original CBSL PDFs).*
2. Department of Agriculture, Sri Lanka (DOA). *NAICC Publications — Crop Calendar & HORDI Crop/Variety Pages* (`Carrot`, `Beans`, `Tomato`, `Brinjal`, `Cabbage`, `Pumpkin`, `Snake gourd`, `Potato`). URL: https://doa.gov.lk/naicc-publications-crop-calender/ *(Inspected on `2026-12-03` in `docs/DATA_SOURCES.md`; cross-verify final citations — **UNVERIFIED** for academic print).*
3. Wasala, W. M. C. B., Rathnayake, R. M. R. N. K., Gunawardhane, C. R., Wijewardhane, R. M. N. A., Hettiarachchi, M. H. S., & Ekanayake, E. M. D. K. (2025). *Present Status of Postharvest Practices and Losses of Economically Important Fruits and Vegetables in Sri Lanka.* International Journal of Environmental & Agriculture Research (IJOEAR), 11(8), 176–183. Link: *None provided in proposal — verify primary paper* — **`UNVERIFIED`**.
4. Rajapaksha, L., Gunathilake, D. M. C. C., Pathirana, S. M., & Fernando, T. N. (2021). *Reducing post-harvest losses in fruits and vegetables for ensuring food security — Case of Sri Lanka.* MOJ Food Processing & Technology, 9(1), 7–16. Link: *None provided in proposal — verify primary paper* — **`UNVERIFIED`**.
5. Kumara, et al. (2018). *Supermarket Food Waste and Current Waste Reduction, Resource Recovery and Reuse Practices — Case Study from Colombo Metropolitan Area, Sri Lanka.* University of Sri Jayewardenepura. Link: *None provided in proposal — verify primary study* — **`UNVERIFIED`**.
6. International Water Management Institute (IWMI) & Food and Agriculture Organization (FAO). (2020). *Quantitative analysis of food waste from wholesale to households in Colombo, Sri Lanka.* Link: *None provided in proposal — verify primary report* — **`UNVERIFIED`**.
7. United Nations Environment Programme (UNEP). (2021). *Food Waste Index Report 2021.* Link: *None provided in proposal — verify primary report* — **`UNVERIFIED`**.
8. Hector Kobbekaduwa Agrarian Research and Training Institute (HARTI). (2024). *Food Information Bulletin (March 2024) & Mobitel 6666 Agri Price Information Service.* Link: *None provided in proposal — verify primary source* — **`UNVERIFIED`**.
9. Department of Census and Statistics, Sri Lanka (DCS). *Volume Index of Agricultural Production (2014–2025) & Extent and Production of Seasonal Crops (2007–2018).* URL: https://www.statistics.gov.lk — **`UNVERIFIED`**.
10. Yakandawala (2023), & Vidanapathirana, R., Champika, J., Rambukwella, R., & Wijesooriya, N. (2018). *Quality and safety issues in fruit and vegetable supply chains in Sri Lanka: A Review.* HARTI Research Report No. 217. Link: *None provided in proposal — verify primary report* — **`UNVERIFIED`**.
11. News & Trade Reports Cited in Proposal Table 5 & Literature (`Sunday Times` Mar 10, 2024; `EconomyNext` 2024; `Lanka Sara` Jan 14, 2024; `Daily News` Apr 23, 2025; `FreshPlaza` 2024; `EDB Sri Lanka` sector overview at https://www.srilankabusiness.com). Link(s): *Individual article URLs omitted in proposal — locate and verify* — **`UNVERIFIED`**.
