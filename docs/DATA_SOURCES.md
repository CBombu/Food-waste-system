# Data Sources

This file records the exact source, metadata, and verification status of every real dataset used in this project.

## 1. Sri Lanka Daily Vegetable Prices (`vegetablesSriLanka`)

- **Package Name:** `vegetablesSriLanka` — *Daily Vegetable Prices of Sri Lanka*
- **Package Version:** `1.1.0`
- **Authors:**
  - Thiyanga S. Talagala (Author, Creator & Maintainer — `ttalagala@sjp.ac.lk`, ORCID: `0000-0002-0656-9789`)
  - Thisuri Jayarathne (Author — ORCID: `0009-0004-3011-4364`)
  - Priyanga Dilini Talagala (Author — ORCID: `0000-0003-2870-7449`)
- **Licence:** `GPL-3`
- **Original Data Source:** Central Bank of Sri Lanka (CBSL) Daily Price Report (*"Accessed from Daily Reports - Central Bank of Sri Lanka"*)
- **Repository URL:** https://github.com/thiyangt/vegetablesSriLanka
- **Package Website:** https://thiyangt.github.io/vegetablesSriLanka/
- **Git Commit Downloaded:** `7e0e41dfb392be984e0837eed3165a6bb3c6d7e0`
- **Download Date:** `2026-12-03`
- **Local Raw File:** `data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda`

### Observed Dataset Structure (Raw `.rda`)
- **Rows:** `129,232`
- **Columns (5):** `Date`, `Item`, `Type`, `Market`, `Price` (LKR per kg)
- **Date Range:** `2016-08-01` to `2026-06-12`
- **Markets (2):** `Dambulla`, `Pettah`
- **Price Types (2):** `Retail`, `Wholesale`
- **Items (15):** `Beans`, `Big Onion (Imp)`, `Big Onion (Local)`, `Brinjal`, `Cabbage`, `Carrot`, `Green Chilli`, `Lime`, `Potato (Imp)`, `Potato (Local)`, `Pumpkin`, `Red Onion (Imp)`, `Red Onion (Local)`, `Snake gourd`, `Tomato`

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
