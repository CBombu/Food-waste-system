# Data Quality Report — `vegetables_srilanka.csv`

Checked on `2026-12-03` using `backend/check_prices.py` on `data/processed/vegetables_srilanka.csv` (converted from `data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda`).

## 1. Raw vs. Processed Policy (`0.00` Prices)
- **Raw data (`data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda`) is kept completely unchanged.**
- The raw file contains **`25` rows with `Price = 0.00`**:
  - `Big Onion (Local)` on `2018-07-02` and `2018-07-03` (8 rows across Dambulla/Pettah, Retail/Wholesale)
  - `Red Onion (Imp)` on `2018-07-16`–`2018-07-19` and `2018-10-26` (16 rows)
  - `Red Onion (Local)` on `2017-10-02` (Pettah Retail, 1 row)
- In **`data/processed/vegetables_srilanka.csv` only**, `backend/convert_prices.py` treats all `Price <= 0` (`25` rows) as **suspected missing values (`NaN`)** so zero prices do not distort averages, percentage changes, or scarcity scores.

## 2. Completeness & Duplicates
- **Total rows:** `129,232` (`5` columns: `Date`, `Item`, `Type`, `Market`, `Price`)
- **Date range:** `2016-08-01` to `2026-06-12` (`2,304` unique dates)
- **Duplicate check:** `0` exact duplicate rows; `0` duplicate `(Date, Item, Type, Market)` keys
- **Missing `Price` count in processed CSV:** `18,859` (`18,834` originally missing in `.rda` + `25` `0.00` rows converted to `NaN`)
- **Valid positive price rows:** `110,373` (range `1.94` to `2,500.00` LKR/kg; median `160.00` LKR/kg; mean `204.76` LKR/kg)

### Rows by Market and Type
| Market | Type | Total Rows | Non-Null Prices | Missing Prices |
|---|---|---:|---:|---:|
| Dambulla | Retail | 32,308 | 26,650 | 5,658 |
| Dambulla | Wholesale | 32,308 | 28,169 | 4,139 |
| Pettah | Retail | 32,308 | 26,605 | 5,703 |
| Pettah | Wholesale | 32,308 | 28,949 | 3,359 |

## 3. Outlier & Anomaly Findings

### A. Per-Item IQR Summary (Non-Null Positive Prices)
Using standard Interquartile Range fences (`Q1 - 1.5 * IQR` and `Q3 + 1.5 * IQR`) per item across all markets/types:

| Item | Non-Null | Missing | Min | Median | Max | High Fence | Low Outliers | High Outliers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Beans | 8,745 | 367 | 30.00 | 230.0 | 1,200.0 | 720.00 | 0 | 106 |
| Big Onion (Imp) | 8,752 | 448 | 10.53 | 125.0 | 775.0 | 299.50 | 0 | 405 |
| Big Onion (Local) | 2,427 | 6,641 | 4.41 | 153.0 | 535.0 | 428.00 | 0 | 4 |
| Brinjal | 8,782 | 362 | 9.00 | 150.0 | 850.0 | 502.50 | 0 | 129 |
| Cabbage | 8,774 | 366 | 10.00 | 110.0 | 750.0 | 345.00 | 0 | 435 |
| Carrot | 8,734 | 382 | 25.00 | 175.0 | 2,100.0 | 557.50 | 0 | 307 |
| Green Chilli | 4,941 | 179 | 55.00 | 325.0 | 1,930.0 | 950.00 | 0 | 281 |
| Lime | 4,950 | 170 | 40.00 | 250.0 | 2,500.0 | 874.38 | 0 | 572 |
| Potato (Imp) | 6,876 | 2,328 | 1.96 | 155.0 | 355.0 | 277.50 | 1 | 43 |
| Potato (Local) | 7,882 | 1,322 | 1.94 | 195.0 | 480.0 | 527.50 | 0 | 0 |
| Pumpkin | 8,752 | 380 | 8.00 | 81.5 | 400.0 | 230.00 | 0 | 153 |
| Red Onion (Imp) | 5,882 | 3,318 | 53.00 | 275.0 | 700.0 | 620.00 | 0 | 25 |
| Red Onion (Local) | 7,376 | 1,824 | 45.00 | 240.0 | 690.0 | 575.00 | 0 | 67 |
| Snake gourd | 8,723 | 405 | 13.00 | 135.0 | 600.0 | 365.00 | 0 | 196 |
| Tomato | 8,777 | 367 | 7.00 | 130.0 | 950.0 | 445.50 | 0 | 590 |

### B. Suspected Data-Entry Errors (`2017-10-02`, Pettah Retail — Not Yet Verified)
Inspecting the lowest positive prices reveals unusually low values concentrated on **`2017-10-02` (Pettah Retail)**. These are **suspected reporting/data-entry errors and have not yet been verified** against the original CBSL Daily Price Report:
- `Potato (Local)`: `1.94` LKR/kg (Dambulla Retail was `140.00`; Pettah Wholesale was `110.00`)
- `Potato (Imp)`: `1.96` LKR/kg (Pettah Wholesale was `80.00`)
- `Big Onion (Local)`: `4.41` LKR/kg (Dambulla Retail was `100.00`; Pettah Wholesale was `85.00`)
- `Big Onion (Imp)`: `10.53` LKR/kg (Dambulla Retail was `120.00`; Pettah Wholesale was `100.00`)
- `Red Onion (Local)`: `0.00` LKR/kg on the same date (marked `NaN` in processed CSV)

Other low wholesale observations—such as `Tomato` at `7.00` (`2018-03-29`, Dambulla Wholesale) and `Pumpkin` at `8.00` (`2018-04-26`, Dambulla Wholesale)—have also not yet been verified against CBSL reports. All suspected errors should be checked or flagged before building Component B.

### C. Unusually High Values (IQR Outliers — Not Confirmed Scarcity Events)
Across all 15 items, `3,313` observations fall above the item-level IQR upper fence (`Q3 + 1.5 * IQR`). These are **statistically unusually high values, not confirmed scarcity events**—they may reflect genuine market spikes or unverified reporting errors until checked against CBSL records:
- **Lime:** highest observed value is `2,500.0` LKR/kg (Pettah Retail) and `2,300.0` LKR/kg (Pettah Wholesale) on `2025-10-13` (with `2,200.0` appearing on multiple October 2025 dates).
- **Carrot:** highest observed value is `2,100.0` LKR/kg (Pettah Retail) and `2,000.0` LKR/kg (Pettah Wholesale) on `2024-01-17`–`2024-01-18`.

## 4. Price Charts for 4 Key Vegetables

Generated by `backend/check_prices.py` (showing Dambulla & Pettah Wholesale and Retail prices from 2016 to 2026):

- **Carrot:** [carrot_prices.png](charts/carrot_prices.png)
- **Beans:** [beans_prices.png](charts/beans_prices.png)
- **Tomato:** [tomato_prices.png](charts/tomato_prices.png)
- **Potato (Local):** [potato_local_prices.png](charts/potato_local_prices.png)
