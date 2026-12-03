# Data Sources

This file records the exact source, metadata, and verification status of every real dataset used in this project.

## 1. Sri Lanka Daily Vegetable Prices (`vegetablesSriLanka`)

- **Package Name:** `vegetablesSriLanka` — *Daily Vegetable Prices of Sri Lanka*
- **Version in Downloaded `DESCRIPTION`:** `1.1.0`
- **Authors:**
  - Thiyanga S. Talagala (Author, Creator & Maintainer — `ttalagala@sjp.ac.lk`, ORCID: `0000-0002-0656-9789`)
  - Thisuri Jayarathne (Author — ORCID: `0009-0004-3011-4364`)
  - Priyanga Dilini Talagala (Author — ORCID: `0000-0003-2870-7449`)
- **Licence:** `GPL-3`
- **Original Data Source:** Central Bank of Sri Lanka (CBSL) Daily Price Report (*"Accessed from Daily Reports - Central Bank of Sri Lanka"*)
- **Repository URL:** https://github.com/thiyangt/vegetablesSriLanka
- **Package Website:** https://thiyangt.github.io/vegetablesSriLanka/
- **GitHub Commit Hash Downloaded:** `7e0e41dfb392be984e0837eed3165a6bb3c6d7e0` (`2026-06-21T00:44:54Z`)
- **Download Date:** `2026-12-03`
- **Local Raw File (untouched):** `data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda`

### Why Our Dataset Has 129,232 Rows vs. 62,908 in the Reference Manual (and Comparison with CRAN)

| Source | `DESCRIPTION` Version | `man/vegetables.srilanka.Rd` Text | Actual `.rda` Rows | Date Range |
|---|---:|---|---:|---|
| **CRAN Release** (`vegetablesSriLanka_1.1.0.tar.gz`, published `2026-05-05`, DOI: `10.32614/CRAN.package.vegetablesSriLanka`) | `1.1.0` | `62908 rows` (stale doc text) | `125,576` | `2016-08-01` to `2026-03-10` |
| **Downloaded GitHub Copy** (commit `7e0e41dfb392be984e0837eed3165a6bb3c6d7e0`, committed `2026-06-21`) | `1.1.0` | `62908 rows` (stale doc text) | `129,232` | `2016-08-01` to `2026-06-12` |

- **Why the reference manual says `62,908`:** In `R/vegetables.srilanka.R` (and the generated `man/vegetables.srilanka.Rd`), the `@format` documentation still states `62908 rows` from an earlier version of the package and was not updated when newer price records were appended.
- **Why our GitHub copy (`129,232` rows) is larger than the CRAN `1.1.0` release (`125,576` rows):** After CRAN published `1.1.0` on `2026-05-05`, the package authors pushed further price updates to GitHub on `2026-05-07` and `2026-06-21` (including `3,656` new rows from `data-raw/21_6_2026.csv` merged by `data-raw/DATASETclean26_6_21.R`: `125,576 + 3,656 = 129,232`) without incrementing `Version: 1.1.0` in `DESCRIPTION`.

### Observed Dataset Structure (`vegetables.srilanka.rda`)
- **Rows:** `129,232`
- **Columns (5):** `Date`, `Item`, `Type`, `Market`, `Price` (LKR per kg)
- **Date Range:** `2016-08-01` to `2026-06-12` (`2,304` unique dates)
- **Markets (2):** `Dambulla`, `Pettah`
- **Price Types (2):** `Retail`, `Wholesale`
- **Items (15):** `Beans`, `Big Onion (Imp)`, `Big Onion (Local)`, `Brinjal`, `Cabbage`, `Carrot`, `Green Chilli`, `Lime`, `Potato (Imp)`, `Potato (Local)`, `Pumpkin`, `Red Onion (Imp)`, `Red Onion (Local)`, `Snake gourd`, `Tomato`

### Processed CSV (`data/processed/vegetables_srilanka.csv`)
- Generated from the untouched raw `.rda` using `backend/convert_prices.py`.
- Same `129,232` rows and `5` columns, with `25` rows where `Price == 0.00` converted to missing (`NaN`) as suspected missing values in processed data only (see `docs/DATA_QUALITY.md`).

### Manual Verification Spot-Check (Against CBSL Daily Price Reports)
10 random non-null rows sampled across 10 different years (`random_state=42`) for manual cross-checking against original CBSL reports:

| Date | Item | Market | Type | Dataset Price (LKR/kg) | CBSL value |
|---|---|---|---|---:|---|
| 2016-11-24 | Potato (Imp) | Pettah | Retail | 120.0 | |
| 2017-03-15 | Beans | Pettah | Wholesale | 120.0 | |
| 2018-03-15 | Pumpkin | Pettah | Wholesale | 42.0 | |
| 2019-01-04 | Cabbage | Pettah | Retail | 113.0 | |
| 2020-04-02 | Snake gourd | Dambulla | Wholesale | 30.0 | |
| 2021-03-10 | Tomato | Dambulla | Retail | 125.0 | |
| 2023-12-19 | Big Onion (Imp) | Dambulla | Retail | 410.0 | |
| 2024-03-13 | Green Chilli | Pettah | Wholesale | 300.0 | |
| 2025-10-30 | Beans | Dambulla | Wholesale | 425.0 | |
| 2026-01-08 | Brinjal | Dambulla | Wholesale | 300.0 | |

---

## 2. Official Department of Agriculture Sri Lanka Crop Calendar Sources (`doa.gov.lk`)

Verified directly from official Department of Agriculture (`doa.gov.lk`) HORDI crop/variety pages and NAICC Crop Calendar charts on `2026-12-03` (implemented in `backend/crop_advisory/crop_calendar.py`). Any item, season, district, or duration not explicitly printed on an official `doa.gov.lk` source is marked **`UNKNOWN`**.

| Crop | Verified Details | Official DOA Source Links |
|---|---|---|
| **Carrot** | All agro-ecological zones (prefers cool up-country); specific months `UNKNOWN`; duration `110` days (`New Kuroda`) / `90` days flowering (`Lanka Carrot`) | https://doa.gov.lk/hordi-crop-carrot/ <br> https://doa.gov.lk/hordi-variety-carrot/ |
| **Beans** | `Badulla`, `Nuwara Eliya`, `Matale`, `Kandy`; `Maha` Nov–Dec, `Yala` Mar–Apr (Badulla); duration `45` (Bush) to `60` (Vine) days | https://doa.gov.lk/hordi-crop-bean/ |
| **Tomato** | All zones except up-country wet zone; nursery mid-March (`Yala`) or end-August (`Maha`); duration `UNKNOWN` | https://doa.gov.lk/hordi-crop-tomato/ <br> https://doa.gov.lk/hordi-variety1-tomato/ |
| **Brinjal** | Up to `1300 m` elevation; season `UNKNOWN`; `25–30` days nursery + harvest `10–12` weeks (`70–84` days) after transplant | https://doa.gov.lk/hordi-crop-brinjal/ |
| **Cabbage** | All zones (prefers up-country cool; heat-tolerant in dry zone); season `UNKNOWN`; duration `90–110` days | https://doa.gov.lk/hordi-crop-cabbage/ |
| **Pumpkin** | Dry & intermediate zones up to `500 m`; `Yala` season; `Pathma` maturity `75–80` days | https://doa.gov.lk/hordi-crop-pumpkin/ <br> https://doa.gov.lk/hordi-variety-pumpkin/ |
| **Snake gourd** | `Matale`, `Kandy`, `Hambantota`, `Kurunegala`, `Ratnapura` (up to `500 m`); Dry zone `Yala`, Wet zone year-round; duration `60–75` days | https://doa.gov.lk/hordi-crop-snake-gourd/ |
| **Potato (Local)** | `Nuwara Eliya`, `Badulla`, `Jaffna`, `Puttalam (Kalpitiya)`; `Maha` Aug–Oct, `Yala` Mar–May (Nuwara Eliya); `Golden Star` `100–110` days | https://doa.gov.lk/hordi-crop-potato/ <br> https://doa.gov.lk/hordi-variety-potato/ <br> https://doa.gov.lk/naicc-publications-crop-calender/ |
| **Green Chilli** | 13 Dry/Intermediate NAICC districts; `Maha` Sep–Nov, `Yala` Mar–May; exact harvest days `UNKNOWN` (`16` weeks top-dressing schedule) | https://doa.gov.lk/naicc-publications-crop-calender/ |
| **Big Onion (Local)** | 17 Dry/Intermediate NAICC districts; `Yala` (cultivation from mid-March, harvest Oct); exact days `UNKNOWN` | https://doa.gov.lk/naicc-publications-crop-calender/ |
| **Red Onion (Local)** | 17 NAICC Dry Zone districts; `Maha` Dec–Jan, `Yala` May–Jun; exact days `UNKNOWN` (~3 months on chart) | https://doa.gov.lk/naicc-publications-crop-calender/ |
| **Lime** | `UNKNOWN` (no official English DOA crop calendar / HORDI crop page found) | https://doa.gov.lk/naicc-publications-crop-calender/ |
