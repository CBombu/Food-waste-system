# Component B Evaluation — Historical Backtest (`docs/EVALUATION.md`)

- **Date:** `2026-12-03`
- **Branch:** `main` (merged from `component-b-crop-advisory`)
- **Script:** `backend/crop_advisory/backtest.py`
- **Command:** `.\.venv\Scripts\python.exe -m backend.crop_advisory.backtest`
- **Dataset:** Real Sri Lanka wholesale prices (`data/processed/vegetables_srilanka.csv`, `Wholesale`, `Dambulla` & `Pettah`, `2016-08-01` to `2026-06-12`; **zero `SIMULATED` data used**).

---

## 1. Pre-Defined Surge Threshold & Experimental Protocol

Defined **before** running the backtest:
1. **Past-only constraint:** At each decision week `t` (requiring `prior_years_count >= 2`), models receive **only** weekly rows with `week_start <= t`, and seasonal baselines use strictly prior calendar years (`iso_year < t.year`).
2. **Ground-truth surge definition:** Looking ahead to the **4-to-8-week window** (`[t + 4w, t + 8w]`, requiring `>= 2` observed weeks), an actual surge (`actual_surge = True`) occurs if the realised median wholesale price in `[t + 4w, t + 8w]` is **`>= 1.50x` (`+50%`)** of the historical 4–8 week seasonal baseline known at week `t`.
3. **Models compared:**
   - **Scarcity Flag (`score >= 40`):** Flags when the Step 16 multi-factor score (current ratio + 4-week excess trend + 4–8w seasonal tightening) is `>= 40.0`.
   - **Naive Seasonal Baseline (`ratio >= 1.50x`):** Flags simply when current week `t` price is already `>= 1.50x` its past-only seasonal baseline.

---

## 2. Overall Backtest Results (`9,928` Evaluated `(Item, Market, Week)` Points)

- **Total evaluated points:** `9,928` (`5,147` actual surge weeks, `4,781` non-surge weeks)

| Model | TP | FP | FN | TN | Precision | Recall | F1 | False Alarm Rate (`FP / (FP+TN)`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Scarcity Flag (`score >= 40`)** | 3,409 | 1,596 | 1,738 | 3,185 | **0.681** | **0.662** | **0.672** | **0.334** |
| **Naive Seasonal Baseline (`ratio >= 1.50x`)** | 3,551 | 1,314 | 1,596 | 3,467 | **0.730** | **0.690** | **0.709** | **0.275** |

### Honest Assessment (Where the Prototype Underperformed)
- **The Naive Seasonal Baseline (`ratio >= 1.50x`) outperformed our prototype Scarcity Flag (`score >= 40`) overall** on Precision (`0.730` vs. `0.681`), Recall (`0.690` vs. `0.662`), F1 (`0.709` vs. `0.672`), and False Alarm Rate (`0.275` vs. `0.334`).
- **Why this happened:**
  1. Multi-year nominal inflation in Sri Lanka (particularly 2022–2024 vs. 2016–2021 baselines) kept many crops persistently above `1.50x` earlier nominal baselines (`5,147 / 9,928 = 51.8%` surge base rate under an unadjusted nominal `1.50x` definition). Because prices stayed elevated across consecutive months, the naive current-level check (`ratio >= 1.50x`) directly mirrored persistence.
  2. Our Scarcity Flag's extra trend (`+35` pts) and forward-tightening (`+25` pts) terms raised false alarms (`+282` more FPs than Naive) on temporary short-term price bounces that reverted before weeks 4–8, while missing plateaued high-price weeks whose 4-week slope had flattened (`+142` more FNs).
  3. **Weakest crop:** `Potato (Imp)` performed poorly under both models (`Scarcity Precision = 0.3922`, `Recall = 0.3828`), likely because imported potato supply/prices follow import/tariff cycles rather than domestic weather seasonality. `Tomato` also had a high false alarm rate (`0.5137`).

---

## 3. Per-Crop Breakdown (`Wholesale`, Dambulla + Pettah)

| Item | Weeks | Surges | Scarcity Flags | Scarcity Prec | Scarcity Rec | Scarcity FAR | Naive Flags | Naive Prec | Naive Rec | Naive FAR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Beans | 785 | 509 | 467 | 0.7559 | 0.6935 | 0.4130 | 462 | 0.7900 | 0.7171 | 0.3514 |
| Big Onion (Imp) | 789 | 322 | 296 | 0.6149 | 0.5652 | 0.2441 | 294 | 0.6837 | 0.6242 | 0.1991 |
| Big Onion (Local) | 162 | 105 | 80 | 0.8375 | 0.6381 | 0.2281 | 77 | 0.8961 | 0.6571 | 0.1404 |
| Brinjal | 785 | 537 | 503 | 0.7873 | 0.7374 | 0.4315 | 495 | 0.8485 | 0.7821 | 0.3024 |
| Cabbage | 785 | 443 | 436 | 0.6835 | 0.6727 | 0.4035 | 434 | 0.6912 | 0.6772 | 0.3918 |
| Carrot | 784 | 401 | 422 | 0.6635 | 0.6983 | 0.3708 | 398 | 0.6809 | 0.6758 | 0.3316 |
| Green Chilli | 353 | 130 | 148 | 0.6081 | 0.6923 | 0.2601 | 122 | 0.7459 | 0.7000 | 0.1390 |
| Lime | 353 | 170 | 175 | 0.7086 | 0.7294 | 0.2787 | 165 | 0.7030 | 0.6824 | 0.2678 |
| Potato (Imp) | 730 | 209 | 204 | 0.3922 | 0.3828 | 0.2380 | 225 | 0.5156 | 0.5550 | 0.2092 |
| Potato (Local) | 782 | 444 | 419 | 0.8449 | 0.7973 | 0.1923 | 426 | 0.9061 | 0.8694 | 0.1183 |
| Pumpkin | 785 | 379 | 368 | 0.5815 | 0.5646 | 0.3793 | 347 | 0.6023 | 0.5515 | 0.3399 |
| Red Onion (Imp) | 539 | 258 | 248 | 0.6129 | 0.5891 | 0.3416 | 249 | 0.6867 | 0.6628 | 0.2776 |
| Red Onion (Local) | 727 | 319 | 331 | 0.6314 | 0.6552 | 0.2990 | 311 | 0.7138 | 0.6959 | 0.2181 |
| Snake gourd | 784 | 465 | 454 | 0.7159 | 0.6989 | 0.4044 | 442 | 0.7602 | 0.7226 | 0.3323 |
| Tomato | 785 | 456 | 454 | 0.6278 | 0.6250 | 0.5137 | 418 | 0.6651 | 0.6096 | 0.4255 |

*(Notes: `FAR` = False Alarm Rate. `Big Onion (Local)` has fewer evaluated weeks (`162`) because it is seasonal with many missing weeks in the raw dataset. Future improvement: inflation-adjusting nominal LKR prices or evaluating against a rolling 3-year seasonal baseline rather than all years since 2016 should reduce inflation bias.)*

---

## 4. Component A -> Component B Signal Isolation Check

- Although live recommendations (`GET /advisory/scarcity`, `GET /advisory/farmers/{farmer_id}/recommendations`) optionally incorporate the anonymised `SIMULATED` retail depletion signal from Component A (`backend/crop_advisory/demand_signal.py`), `backend/crop_advisory/backtest.py` **never** imports `demand_signal` or reads simulated retail readings (`verified in tests/test_integration_signal.py::test_backtest_module_strictly_excludes_simulated_demand_signal`).
- Therefore, all metrics reported in Sections 2 and 3 remain pure historical measurements on real Sri Lankan price data.
