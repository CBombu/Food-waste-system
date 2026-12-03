# Data Dictionary — Smart Food Wastage Management System

This dictionary defines the real secondary price dataset already in the repository and the planned database tables/fields for Component A and Component B (`[Prototype]`).

---

## 1. Real Secondary Dataset (`data/processed/vegetables_srilanka.csv`)

Source: `vegetablesSriLanka` v1.1.0 (GitHub commit `7e0e41dfb392be984e0837eed3165a6bb3c6d7e0`), originally from Central Bank of Sri Lanka (CBSL) Daily Price Reports. Raw `.rda` in `data/raw/` is untouched.

| Column | Type | Unit / Format | Allowed Values / Range | Notes |
|---|---|---|---|---|
| `Date` | Date (`YYYY-MM-DD`) | Calendar date | `2016-08-01` to `2026-06-12` (`2,304` unique dates) | Non-null |
| `Item` | String | Vegetable name | 15 items (`Beans`, `Big Onion (Imp)`, `Big Onion (Local)`, `Brinjal`, `Cabbage`, `Carrot`, `Green Chilli`, `Lime`, `Potato (Imp)`, `Potato (Local)`, `Pumpkin`, `Red Onion (Imp)`, `Red Onion (Local)`, `Snake gourd`, `Tomato`) | Non-null |
| `Type` | String | Price tier | `Retail`, `Wholesale` | Non-null |
| `Market` | String | Market hub | `Dambulla`, `Pettah` | Non-null |
| `Price` | Float (nullable) | LKR per kg | `> 0` (`1.94` to `2,500.00` observed) or `NaN` | `25` raw `0.00` entries converted to `NaN` in processed CSV only; `18,859` total missing |

---

## 2. Component A — Shelf Monitoring Database (`SQLite`, `[Prototype]`)

All sensor readings and product test records generated without physical hardware must carry `is_simulated = 1` (and display `SIMULATED` in exports/UI).

### Table: `stores`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Unique store ID |
| `name` | TEXT | NOT NULL | Store name (e.g., `Colombo Pilot Mart [SIMULATED]`) |
| `location` | TEXT | NULLABLE | City/district |

### Table: `aisles`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Unique aisle ID |
| `store_id` | INTEGER | FK -> `stores.id`, NOT NULL | Parent store |
| `name` | TEXT | NOT NULL | Aisle label (e.g., `Fresh Produce`) |

### Table: `shelves`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Unique shelf ID |
| `aisle_id` | INTEGER | FK -> `aisles.id`, NOT NULL | Parent aisle |
| `code` | TEXT | NOT NULL | Shelf code (e.g., `S1-TRAY-01`) |
| `qr_rfid_tag` | TEXT | UNIQUE, NOT NULL | Physical/simulated QR or RFID tag mapping sensor to shelf |

### Table: `products`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Unique product SKU ID |
| `name` | TEXT | NOT NULL | Produce name (e.g., `Carrot`, `Banana`) |
| `category` | TEXT | NOT NULL | `vegetable`, `soft_fruit`, or `hard_fruit` |
| `unit_weight_g` | REAL | NOT NULL, `> 0` | Average weight of 1 unit in grams (used to estimate stock count) |
| `supplier_lead_time_hours` | REAL | NOT NULL, `> 0` | Hours required for supplier delivery after ordering |
| `expected_sales_rate_g_per_hr` | REAL | NOT NULL, `>= 0` | Baseline normal sales depletion rate (grams/hour) |
| `is_simulated` | INTEGER | NOT NULL, DEFAULT 1 | `1` for simulated prototype items |

### Table: `sensors`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `sensor_id` | TEXT | PK | Sensor identifier (e.g., `ESP32-SIM-01`) |
| `shelf_id` | INTEGER | FK -> `shelves.id`, NOT NULL | Assigned shelf location |
| `product_id` | INTEGER | FK -> `products.id`, NOT NULL | Product currently placed on this shelf |
| `status` | TEXT | NOT NULL | `active` or `inactive` |
| `is_simulated` | INTEGER | NOT NULL, DEFAULT 1 | `1` when driven by Python simulator |

### Table: `readings`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Reading ID |
| `sensor_id` | TEXT | FK -> `sensors.sensor_id`, NOT NULL | Source sensor |
| `timestamp` | TEXT | NOT NULL, ISO-8601 UTC | Reading time; `(sensor_id, timestamp)` is UNIQUE (rejects duplicates) |
| `weight_g` | REAL | NOT NULL, `>= 0` | Measured tray weight in grams (negative values rejected) |
| `is_simulated` | INTEGER | NOT NULL, DEFAULT 1 | Always `1` for simulator data |
| `created_at` | TEXT | NOT NULL | Server ingestion timestamp |

### Table: `alerts`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Alert ID |
| `sensor_id` | TEXT | FK -> `sensors.sensor_id`, NOT NULL | Triggering sensor |
| `product_id` | INTEGER | FK -> `products.id`, NOT NULL | Affected product |
| `alert_type` | TEXT | NOT NULL | `REORDER_SUGGESTION` or `SPOILAGE_RISK` |
| `reason` | TEXT | NOT NULL | Human-readable explanation (projected stock-out vs. lead time, or depletion drop %) |
| `projected_stockout_at` | TEXT | NULLABLE | Estimated stock-out ISO timestamp |
| `mock_channel_payload` | TEXT | NULLABLE | Mock SMS/email alert message text |
| `is_simulated` | INTEGER | NOT NULL, DEFAULT 1 | `1` if derived from simulated readings |
| `created_at` | TEXT | NOT NULL | Alert generation timestamp |

### Table: `users`
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | User ID |
| `username` | TEXT | UNIQUE, NOT NULL | Store owner login name |
| `password_hash` | TEXT | NOT NULL | Salted password hash (never plain text) |
| `role` | TEXT | NOT NULL | `owner` |

---

## 3. Component B — Crop Advisory Data Structures (`[Prototype]`)

### Table / Dataset: `weekly_scarcity_signals`
| Field | Type | Constraints / Range | Description |
|---|---|---|---|
| `week_start` | Date (`YYYY-MM-DD`) | NOT NULL | Monday start date of weekly aggregation |
| `item` | TEXT | NOT NULL | Vegetable name matching `vegetables_srilanka.csv` |
| `market` | TEXT | `Dambulla` or `Pettah` | Wholesale/retail reference market |
| `weekly_price_lkr` | REAL | `> 0` (nullable) | Weekly mean/median price (LKR/kg) |
| `seasonal_baseline_lkr` | REAL | `> 0` | Multi-year historical baseline for that week-of-year (past data only) |
| `scarcity_score` | REAL | Float | Explainable trend-vs-baseline scarcity score (4–8 week horizon) |
| `is_scarce_flag` | INTEGER | `0` or `1` | `1` when score exceeds pre-defined threshold |

### Table: `crop_calendar`
| Field | Type | Constraints / Values | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Entry ID |
| `crop_name` | TEXT | NOT NULL | Vegetable / crop name |
| `district` | TEXT | NOT NULL | Sri Lankan administrative district |
| `season` | TEXT | `Maha`, `Yala`, `Both`, or `UNKNOWN` | Natural growing season (`Maha`: Sep–Mar, `Yala`: May–Aug) |
| `planting_months` | TEXT | NOT NULL | Viable planting window or `UNKNOWN` |
| `growing_duration_days` | INTEGER | NULLABLE | Typical days from planting to harvest |
| `source_url` | TEXT | NOT NULL | Official Department of Agriculture source URL |

### Table: `farmer_profiles` (`SIMULATED`)
| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, Auto | Farmer ID |
| `name` | TEXT | NOT NULL | Display name (marked `SIMULATED`) |
| `district` | TEXT | NOT NULL | Farmer's district |
| `land_extent_acres` | REAL | NOT NULL, `> 0` | Available cultivation area |
| `irrigation_type` | TEXT | NOT NULL | `irrigated`, `rainfed`, or `mixed` |
| `past_crops` | TEXT | NOT NULL | Comma-separated past crops |
| `is_simulated` | INTEGER | NOT NULL, DEFAULT 1 | `1` for prototype profiles |

### Table: `crop_advisories` & `planting_outcomes`
| Table | Field | Type | Description |
|---|---|---|---|
| `crop_advisories` | `farmer_id`, `generated_at`, `rank` (`1..3`), `crop_name`, `scarcity_score`, `reason`, `mock_sms_text`, `is_simulated` | Mixed | Ranked non-mandatory suggestions after Natural-Cycle Constraint Filter |
| `planting_outcomes` | `id`, `advisory_id`, `farmer_id`, `planted_crop`, `planted_date`, `actual_yield_kg`, `notes` | Mixed | Feedback loop logging farmer choices and outcomes |
