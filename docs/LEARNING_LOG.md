# Learning Log

A simple step-by-step diary of what we built, why we built it, and questions someone might ask about it.

---

## Day 1 — Step 1: Create Project Folders

### What we did
We created our main project folders inside `d:\sliit\intern\food-waste-system`:
- `backend/` — for the server ("brain") that receives readings and makes calculations
- `simulator/` — for the pretend shelf weight sensors
- `frontend/` — for the web pages people see and click
- `data/raw/` — for original downloaded data files (kept untouched)
- `data/processed/` — for cleaned CSV files ready for Python to use
- `tests/` — for automatic checks that prove our code works
- `docs/` — for notes, data sources, and this learning log
- `paper/` — for our research paper and evaluation outputs

### Why we did it
Imagine sorting LEGO bricks into labeled bowls before building a big castle. Keeping sensor simulation, backend logic, website screens, raw data, cleaned data, and tests in separate folders stops everything from turning into one messy pile. Keeping `data/raw/` separate from `data/processed/` also protects original data so we never accidentally overwrite it.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we have both `data/raw/` and `data/processed/` instead of just one `data/` folder?**
   **A:** `data/raw/` is like keeping the original receipt in a safe drawer—we never edit it. `data/processed/` holds our cleaned-up copies (like CSV files). If we ever make a mistake while cleaning, we still have the untouched original in `data/raw/`.

2. **Q: Why are the simulator, backend, and frontend in different folders?**
   **A:** Because each one does a different job. The `simulator/` pretends to be hardware sensors on a shelf, the `backend/` stores and analyzes the numbers, and the `frontend/` shows them on a screen. Separating them makes each part easier to build, fix, and test on its own.

---

## Day 1 — Step 2: Initialize Git Repository, Remote, and Component Branches

### What we did
- Turned our project folder into a Git repository with `main` as the starting branch (`git init -b main`).
- Connected it to our GitHub repository (`https://github.com/CBombu/Food-waste-system.git`) as `origin`.
- Created `.gitignore` so temporary files (like `.venv/`, `__pycache__/`, `node_modules/`, and `.env`) are not accidentally saved to Git.
- Added tiny `.gitkeep` files inside empty folders so Git saves our folder structure.
- Made our first commit on `main`.
- Created two separate branches from `main` for the two components of the project:
  - `component-a-shelf-monitoring` (for Component A: shelf weight simulator, stock/spoilage monitoring, and dashboard)
  - `component-b-crop-advisory` (for Component B: vegetable price scarcity analysis, seasonal filter, and farmer advisory)

### Why we did it
Git works like a video game save system. A commit is a save point, and pushing to GitHub backs up our work online. Creating separate branches is like making two separate worktables: we can build Component A on one branch and Component B on the other without breaking each other's code, while `main` stays clean and holds our shared setup and data.

### Questions someone might ask me (with simple answers)
1. **Q: Why did we put `.gitignore` in the project before our first commit?**
   **A:** `.gitignore` is a "do not pack this" list. Tools like Python virtual environments (`.venv/`) and Node packages (`node_modules/`) contain thousands of downloaded files that are huge and easy to reinstall—saving them in Git would slow everything down and clutter our history.

2. **Q: Why make separate branches (`component-a-shelf-monitoring` and `component-b-crop-advisory`) instead of doing everything directly on `main`?**
   **A:** Branches let us work on Component A and Component B safely in parallel. If something breaks while building Component A, Component B and `main` stay untouched and working. Once a feature is tested and working, we merge it into `main`.

---

## Day 1 — Step 3: Create a Python Virtual Environment (`.venv`)

### What we did
- Created a private Python virtual environment folder named `.venv` using Python 3.11.9.
- Checked that `.venv/` is listed in `.gitignore` so Git ignores all those temporary library files.
- Installed `pandas` (for reading and working with tables/CSVs) and `pyreadr` (for reading R data files like `.rda`) inside `.venv`.
- Saved the exact package versions into `requirements.txt` so anyone can recreate the same setup.

### Why we did it
A virtual environment is like a private toy box just for this project. Installing Python packages inside `.venv` keeps them separate from the rest of your Windows computer, so different projects never fight over different package versions. `requirements.txt` is like the ingredient list on the outside of the box so you or a teammate can rebuild the exact same environment anytime.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we use `.venv` instead of installing `pandas` globally on Windows?**
   **A:** Different projects sometimes need different versions of the same package. A `.venv` keeps each project's packages neatly isolated so updating one project never breaks another.

2. **Q: If `.venv` is ignored in `.gitignore`, how does someone else get the packages when they clone our GitHub repo?**
   **A:** They use `requirements.txt`! After cloning the repo and making their own `.venv`, they run `pip install -r requirements.txt` to install the exact same package versions.

---

## Day 1 — Step 4: Download `vegetablesSriLanka` Price Data & Record Source

### What we did
- Downloaded the `vegetablesSriLanka` R data package from `https://github.com/thiyangt/vegetablesSriLanka` into `data/raw/vegetablesSriLanka/`.
- Read its `DESCRIPTION` and documentation files to find the exact package version (`1.1.0`), authors, licence (`GPL-3`), and original source (Central Bank of Sri Lanka Daily Price Report).
- Used `pyreadr` inside `.venv` to inspect `data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda` without changing it (`129,232` rows, 5 columns, `2016-08-01` to `2026-06-12`, 15 items, `Dambulla` and `Pettah` markets, `Retail` and `Wholesale` types).
- Recorded all dataset metadata and a 10-row spot-check table (across 10 different years) in `docs/DATA_SOURCES.md`.

### Why we did it
Before using real-world numbers in a research or software project, we must keep an untouched copy in `data/raw/`, write down exactly who made it and what licence it has, and spot-check a few random rows against the original Central Bank reports so we trust our data.

### Questions someone might ask me (with simple answers)
1. **Q: Why can't we just download a dataset and start using it without writing `docs/DATA_SOURCES.md`?**
   **A:** Writing down the source, version, authors, licence, and download date proves our data is real (not made up), respects the creators' GPL-3 licence, and lets anyone reproduce our exact results later.

2. **Q: Why are we spot-checking 10 random rows against the Central Bank of Sri Lanka reports?**
   **A:** Even well-made datasets can have typos or copy errors. Checking 10 random dates across different years against the original CBSL reports gives us confidence that the numbers match reality before we build our crop advisory model on top of them.

---

## Day 1 — Step 5: Convert the `.rda` Dataset to CSV

### What we did
- Created a small Python script `backend/convert_prices.py`.
- Used `pyreadr` to read `data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda` and `pandas` (`df.to_csv(..., index=False)`) to save it as `data/processed/vegetables_srilanka.csv`.
- Kept the original `.rda` file in `data/raw/` untouched.

### Why we did it
`.rda` is a special format made for the R programming language, so Excel, VS Code, and most Python tools cannot open it directly. Converting it into a `.csv` (Comma-Separated Values) file turns it into a universal plain-text table that Python, pandas, and spreadsheet apps can read easily.

### Questions someone might ask me (with simple answers)
1. **Q: Why did we pass `index=False` when saving the CSV?**
   **A:** By default, `pandas` adds an extra column of row numbers (`0, 1, 2, ...`) at the start of the CSV. Passing `index=False` avoids adding that extra unwanted column so our CSV keeps the exact 5 original columns (`Date`, `Item`, `Type`, `Market`, `Price`).

2. **Q: Why didn't we save the new CSV file inside `data/raw/`?**
   **A:** Because `data/raw/` is strictly for original, untouched files from outside sources. Any file our own code creates or converts goes into `data/processed/` so we always know which files are original and which ones we generated.

---

## Day 1 — Step 6: Check the Converted CSV Data

### What we did
- Created `backend/check_prices.py` to inspect `data/processed/vegetables_srilanka.csv` with `pandas`.
- Verified the CSV has the exact same `129,232` rows and `5` columns (`Date`, `Item`, `Type`, `Market`, `Price`) across `2,304` unique dates (`2016-08-01` to `2026-06-12`).
- Checked for duplicates (`0` duplicate rows and `0` duplicate keys) and missing or strange prices (`18,834` missing `Price` entries and `25` zero prices `0.00`, leaving `110,398` non-null prices ranging from `0.00` to `2,500.00` LKR/kg).

### Why we did it
Just like tasting soup before serving it, you should always check a dataset right after converting it. Finding out early that there are no duplicate dates—but that there *are* missing days and `25` zero (`0.00`) prices—prevents bugs later when we build the Component B price-trend and scarcity model.

### Questions someone might ask me (with simple answers)
1. **Q: Why does the dataset have `18,834` missing prices and `25` zero prices?**
   **A:** Markets aren't open every single day, some local/imported crops aren't traded every day (like `Big Onion (Local)` during off-seasons), and `0.00` entries are likely reporting placeholders rather than free vegetables. Checking this now tells us we must handle missing/zero values carefully in Component B instead of letting them distort averages.

2. **Q: Why did we check for duplicate `(Date, Item, Type, Market)` keys?**
   **A:** If the same vegetable on the same day at the same market appeared twice, it could accidentally get counted twice in averages or confuse time-series forecasting. Confirming `0` duplicate keys means each row represents a unique daily price record.

---

## Day 1 — Verification, Outlier Check, and Charts

### What we did
- Checked why our downloaded dataset has `129,232` rows while the package reference manual says `62,908` rows: compared our downloaded GitHub commit (`7e0e41dfb392be984e0837eed3165a6bb3c6d7e0`, `DESCRIPTION` version `1.1.0`) against the CRAN `1.1.0` tarball (`125,576` rows, published `2026-05-05`), and recorded the exact explanation in `docs/DATA_SOURCES.md`.
- Updated `backend/convert_prices.py` to treat the `25` rows with `0.00` prices as missing (`NaN`) in `data/processed/vegetables_srilanka.csv` only, leaving `data/raw/` untouched.
- Installed `matplotlib` (`3.11.2`) in `.venv`, updated `backend/check_prices.py` to calculate IQR outlier summaries and generate 4 PNG price charts (`Carrot`, `Beans`, `Tomato`, `Potato (Local)`) in `docs/charts/`, and wrote `docs/DATA_QUALITY.md`.

### Why we did it
Real-world datasets often have stale documentation numbers, `0.00` placeholders, and occasional reporting glitches (like the `2017-10-02` Pettah Retail tiny numbers). Documenting the exact package commit vs. CRAN release, cleaning `0.00` only in `data/processed/`, and plotting 4 vegetables helps us spot real scarcity spikes (like January 2024 carrots) versus data errors before building Component B.

### Questions someone might ask me (with simple answers)
1. **Q: Why didn't we delete the `0.00` prices inside the raw `.rda` file?**
   **A:** We never edit `data/raw/` because it is our untouched original evidence. Instead, we clean `0.00` into `NaN` inside `data/processed/vegetables_srilanka.csv` and write down that rule in `docs/DATA_QUALITY.md` so everything stays repeatable and honest.

2. **Q: Are high price spikes like `2,100` LKR/kg for Carrot data errors that we should remove?**
   **A:** They are statistically unusually high values (IQR outliers), not yet confirmed as either scarcity events or errors. We keep them documented in `docs/DATA_QUALITY.md` rather than silently deleting them, and verify important spikes against CBSL Daily Price Reports before trusting them in Component B.

---

## Step 6 (PROMPT_GUIDE.md): Requirements, Data Dictionary, and Design

### What we did
- Fixed `docs/DATA_QUALITY.md` so IQR outliers are clearly described as unusually high values (not confirmed scarcity events) and the `2017-10-02` Pettah Retail prices are clearly marked as suspected errors, not yet verified.
- Created `docs/REQUIREMENTS.md` with numbered Functional Requirements (`FR-01` to `FR-24`) and Non-Functional Requirements (`NFR-01` to `NFR-07`) covering all proposal objectives, each tagged `[Prototype]` or `[Future Work]`.
- Created `docs/DATA_DICTIONARY.md` defining every column/table for the real vegetable price CSV, Component A's SQLite shelf-monitoring schema, and Component B's crop-advisory schema.
- Created `docs/DESIGN.md` with three Mermaid diagrams: the 3-layer system architecture, the SQLite Entity-Relationship Diagram, and Component B's scarcity-then-season-filter pipeline.

### Why we did it
Before building houses or writing application code, builders draw blueprints. Writing down exact requirements (`[Prototype]` vs. `[Future Work]`), table columns, and architecture diagrams stops us from forgetting proposal goals, keeps Component A and B fitting together cleanly, and prevents simulated data from mixing into real historical tests.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we tag requirements as `[Prototype]` vs. `[Future Work]`?**
   **A:** Because we don't have physical ESP32 hardware, load cells, or a live 8-week supermarket trial yet. Tagging them clearly keeps our software prototype honest—we build and test all the software brains now while clearly marking physical hardware and field trials as future work.

2. **Q: In Component B's design, why does the Natural-Cycle Constraint Filter run *after* the Scarcity Forecast Engine instead of before?**
   **A:** First we look at prices and demand to learn *what the market needs* in 4–8 weeks, and *then* we filter that list to crops that can actually grow in the farmer's district and season (`Maha` or `Yala`). Running it in that order keeps market signals separate from farming rules and matches Section 5.2–5.3 of the proposal.

---

## Step 7 (Component A): SQLite Database via SQLAlchemy

### What we did
- Switched to the `component-a-shelf-monitoring` branch and fast-forward merged `main` into it.
- Installed `SQLAlchemy` (`2.1.9`) in `.venv` and updated `requirements.txt`.
- Documented the SQLite + SQLAlchemy choice in `docs/DESIGN.md`.
- Created `backend/database.py` (engine, session factory, `PRAGMA foreign_keys=ON`, and `DATABASE_URL` env override) and `backend/models.py` (`Store`, `Aisle`, `Shelf`, `Product`, `Sensor`, `Reading` with uniqueness and non-negative weight checks).
- Created `backend/seed_db.py` to create the tables in `data/food_waste.db` and insert 1 store, 2 aisles, 4 shelves, 4 `SIMULATED` products (`Carrot`, `Beans`, `Tomato`, `Banana`), 4 `SIMULATED` sensors, and 4 initial `SIMULATED` readings.
- Created and ran `tests/test_database.py` to verify idempotent seeding and database constraints.

### Why we did it
Think of SQLite as a single-file filing cabinet on our laptop, and SQLAlchemy as a translator that speaks to that filing cabinet for us. Using SQLAlchemy keeps our local prototype simple with SQLite today, while letting us switch to PostgreSQL later just by changing `DATABASE_URL`—without rewriting our tables or queries.

### Questions someone might ask me (with simple answers)
1. **Q: Why use SQLAlchemy instead of writing raw `sqlite3` SQL commands everywhere?**
   **A:** Raw `sqlite3` SQL only works for SQLite and mixes SQL strings into Python code. SQLAlchemy lets us define tables as clean Python classes and switch to PostgreSQL in the future just by changing one connection string (`DATABASE_URL`).

2. **Q: Why is `data/food_waste.db` ignored by Git (`*.db` in `.gitignore`)?**
   **A:** Database `.db` files change every time we run tests or sensor simulations and contain binary data. Instead of saving the database file in Git, we save the Python code (`models.py` and `seed_db.py`) so anyone can rebuild a clean database anytime.

---

## Step 8 (Component A): FastAPI Ingestion & Product API

### What we did
- Installed `fastapi` (`0.165.0`), `uvicorn` (`0.55.0`), and `httpx` (`0.29.0`) in `.venv` and updated `requirements.txt`.
- Created `backend/schemas.py` with Pydantic validation rules for products (`ProductCreate`, `ProductRead`) and sensor weight readings (`ReadingCreate`, `ReadingRead`).
- Created `backend/app.py` with FastAPI endpoints (`GET /health`, `GET /products`, `POST /products`, `GET /sensors`, `GET /readings`, `POST /readings`) connected to SQLite via SQLAlchemy `get_db()`.
- Enforced validation in `POST /readings`: rejects missing fields (`422`), negative `weight_g` (`422`), future timestamps (`422`), unregistered `sensor_id` (`404`), and duplicate `(sensor_id, timestamp)` readings (`409`) with clear error messages.
- Created `tests/test_api.py` (4 API tests) and ran all 6 tests in `tests/` (`Ran 6 tests in 1.016s — OK`), plus verified `http://127.0.0.1:8000/docs`, `/health`, and `/products` return HTTP `200`.

### Why we did it
If our database is the filing cabinet, the FastAPI server is the friendly receptionist at the front door. Before letting any sensor message into the filing cabinet, the receptionist checks that the weight isn't negative, the clock isn't in the future, the sensor actually exists, and the exact same timestamp wasn't already saved.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we reject duplicate `(sensor_id, timestamp)` readings and future timestamps at the API instead of just saving everything?**
   **A:** If a sensor sends the same message twice because of a Wi-Fi retry, saving it twice would corrupt averages and charts; and a future timestamp means the device clock is wrong. Catching bad data at the door keeps our database clean.

2. **Q: What is `http://127.0.0.1:8000/docs`?**
   **A:** FastAPI automatically builds an interactive Swagger UI webpage from our Pydantic schemas so we (and examiners) can view every endpoint and test sending JSON payloads right in the browser.

---

## Step 9 (Component A): Python ESP32 Sensor Simulator (`SIMULATED`)

### What we did
- Created `simulator/__init__.py` and `simulator/sensor_sim.py` to act as pretend ESP32 + load cell shelf nodes sending 5-minute readings with accelerated time.
- Built 5 test scenarios, all tagged `is_simulated = 1` and `[SIMULATED]`:
  1. `normal_sales` (`ESP32-SIM-01`) — steady weight drop
  2. `restock` (`ESP32-SIM-02`) — steady drop plus a `+4000 g` restock jump
  3. `slow_sales` (`ESP32-SIM-04`) — slow depletion (`3 g` per 5 min) for spoilage-risk testing
  4. `missing_readings` (`ESP32-SIM-03`) — skipped 5-minute intervals
  5. `bad_values` (`ESP32-SIM-01`) — missing field, negative weight, future timestamp, and duplicate timestamp (all rejected by the API)
- Created `tests/test_simulator.py` and ran all 8 tests (`Ran 8 tests in 2.654s — OK`).
- Verified live against `uvicorn`: sent `97` events (`93` accepted, `4` rejected, `unexpected=0`), and confirmed `97` total readings in `data/food_waste.db` via `GET /readings`.

### Why we did it
We do not have physical ESP32 microcontrollers or load-cell scales yet, and waiting 2 real hours for 5-minute readings would be way too slow. Our simulator lets us test normal shopping, restocking, spoilage-risk slowdowns, Wi-Fi dropouts, and bad sensor data in under 1 second without fake claims.

### Questions someone might ask me (with simple answers)
1. **Q: How does "accelerated time" work without failing the API's future-timestamp check?**
   **A:** The simulator generates valid 5-minute timestamps ending just before "now" (in the recent past) and sends them with a tiny `0.02 s` pause between HTTP calls. Only the deliberate `bad_values_future` test sends a future timestamp to prove the API blocks it.

2. **Q: Why include a `bad_values` scenario in the simulator?**
   **A:** Real hardware sensors occasionally drop fields, send `-50 g` from calibration glitches, or resend old timestamps when Wi-Fi reconnects. Testing bad values ensures our FastAPI validation catches them before they reach the database.

---

## Step 10 (Component A): Depletion Rate & Projected Stock-Out Time

### What we did
- Created `backend/depletion.py` (`compute_depletion_metrics`) to calculate:
  - Estimated stock count (`latest_weight_g / unit_weight_g`)
  - Depletion rate (`g/hr` and `units/hr`) while ignoring upward restock jumps (`w_curr > w_prev`)
  - Projected stock-out time (`latest_weight_g / depletion_rate_g_per_hr` added to latest timestamp)
  - `"insufficient data"` when there are fewer than 2 depleting intervals or when depletion rate is `0`.
- Added `SensorStockStatus` to `backend/schemas.py` and endpoints `GET /analytics/stock` and `GET /sensors/{sensor_id}/status` to `backend/app.py`.
- Created `tests/test_depletion.py` with a hand-calculated restock example (`1000g -> 800g -> 1800g restock -> 1600g` => `200 g/hr`, `8.0 hours` to stock-out) and edge cases, and ran all 11 tests (`Ran 11 tests in 3.844s — OK`).

### Why we did it
Knowing only the current weight is not enough—a shelf with `1,600 g` left could last 2 days if nobody is buying, or run out in 8 hours if customers are buying fast. Ignoring restock intervals prevents refilling a tray from looking like "negative sales", and returning `"insufficient data"` prevents wild guesses from just 1 reading.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we ignore intervals where weight goes UP (`w_curr > w_prev`)?**
   **A:** When staff refill a shelf, the tray weight jumps up (for example `+4,000 g`). If we included that jump in our average sales rate, it would look like customers put vegetables back on the shelf and mess up our stock-out prediction.

2. **Q: Why return `"insufficient data"` instead of `0` when there is only 1 reading or flat weight?**
   **A:** With only 1 reading you cannot know how fast items are selling, and if depletion is `0 g/hr` dividing remaining weight by `0` is impossible (`division by zero`). Showing `"insufficient data"` is honest and safe.

---

## Step 11 (Component A): Reorder Suggestions & Spoilage-Risk Alerts

### What we did
- Added the `alerts` table (`Alert` model) to `backend/models.py`.
- Created `backend/alerts.py` (`AlertConfig`, `evaluate_alerts_for_sensor`) with configurable thresholds:
  - `REORDER_SUGGESTION` when `hours_until_stockout <= supplier_lead_time_hours + reorder_lead_time_buffer_hours` (explicitly states no automatic order is placed).
  - `SPOILAGE_RISK` when `depletion_rate_g_per_hr` drops below `expected_sales_rate_g_per_hr * threshold` (default `25%`, or `35%` for `soft_fruit` like Banana).
  - Builds mock SMS and email JSON payloads (`mode: "MOCK_ONLY"`, `[SIMULATED]`) without sending real messages.
- Added `POST /analytics/alerts/evaluate` and `GET /analytics/alerts` to `backend/app.py` and schemas to `backend/schemas.py`.
- Created `tests/test_alerts.py` and ran all 15 unit tests (`Ran 15 tests in 6.353s — OK`).

### Why we did it
Seeing numbers on a screen isn't enough if a busy shop owner misses them. Automatically highlighting *when* to reorder (before running empty) and *when* sales suddenly slow down (suggesting produce may be spoiling on the shelf) turns raw weight readings into clear, human-approved actions.

### Questions someone might ask me (with simple answers)
1. **Q: Why does our system only *suggest* a reorder instead of placing the order automatically?**
   **A:** A store owner might already know a holiday is coming, a supplier is delayed, or a tray is being discontinued. Keeping humans in charge prevents unwanted deliveries and wasted stock.

2. **Q: Why does `soft_fruit` (like Banana) have a stricter spoilage-risk threshold (`35%`) than harder vegetables (`25%`)?**
   **A:** As noted in the NIPHM post-harvest research in our proposal, soft fruits like bananas spoil much faster and still suffer high losses even in improved supply chains, so slow movement needs to be flagged earlier.

---

## Step 12 (Component A): `pytest` Scenario Suite & `docs/TEST_REPORT.md`

### What we did
- Installed `pytest` (`9.2.0`) in `.venv`, updated `requirements.txt`, and added `pytest.ini`.
- Created `tests/test_scenarios_e2e.py` testing all 5 `SIMULATED` scenarios end-to-end (`normal_sales` safe & reorder, `restock`, `slow_sales`, `missing_readings`, `bad_values`).
- Ran `pytest -v` and recorded **all actual test runs (including failures)** in `docs/TEST_REPORT.md`:
  - Testing caught two real bugs: (1) a hardcoded `08:00 UTC` seed timestamp in `backend/seed_db.py` colliding with `simulator/sensor_sim.py`, and (2) long multi-hour offline gaps diluting active depletion rates in `backend/depletion.py`.
  - Fixed `seed_db.py` (`now - 1 day`) and `depletion.py` (`max_gap_hours = 2.0`), added `test_ignores_long_overnight_gap`, and verified **`22 passed, 1 warning in 11.72s`**.

### Why we did it
Writing end-to-end scenario tests checks how the database, FastAPI, simulator, depletion math, and alerts behave together. Recording real failures before fixing them proves our tests actually catch real bugs rather than just rubber-stamping our code.

### Questions someone might ask me (with simple answers)
1. **Q: What real bug did `pytest` uncover in `backend/depletion.py`?**
   **A:** When there was a 22-hour gap between yesterday's seeded reading and today's 2-hour stream, averaging across the 22 idle hours pulled the sales rate down from `420 g/hr` to `54 g/hr`, causing false spoilage alerts. Ignoring gaps longer than `max_gap_hours = 2.0` fixed it.

2. **Q: Why did `docs/TEST_REPORT.md` record the failed test runs instead of showing only the final pass?**
   **A:** Honest engineering reports show what broke, why it broke, and how it was fixed—plus Step 12 of `PROMPT_GUIDE.md` explicitly requires recording actual results including failures.

---

## Step 13 (Component A): React (Vite) Web Dashboard

### What we did
- Added CORS middleware (`http://localhost:5173`, `http://127.0.0.1:5173`) and `GET /analytics/weekly-report` (with store-wide aggregated product totals and `mode: "SIMULATED"`) to `backend/app.py` and `backend/schemas.py`, plus a test in `tests/test_api.py`.
- Scaffolded a React + Vite app in `frontend/` (`package.json`, `vite.config.js`, `index.html`, `src/main.jsx`, `src/styles.css`) while keeping `frontend/node_modules/` and `frontend/dist/` ignored in `.gitignore`.
- Built `frontend/src/App.jsx`, `frontend/src/components/DepletionChart.jsx`, and `frontend/src/components/AlertIcon.jsx` with:
  - Prominent `SIMULATED DATA` banner
  - Store > Aisle > Shelf drill-down filters
  - Live shelf stock table (clicking any row updates the chart)
  - SVG depletion curve chart (blue sales drop, green dashed restock jump)
  - Alerts panel with icons, text reasons, and Mock SMS preview (`Evaluate Alerts` button)
  - Last updated timestamp and Weekly Wastage & Store Aggregation Report (`SIMULATED`)
- Verified `npm run build` (`vite build` in `1.67s`, 29 modules) and `pytest -v` (`22 passed, 1 warning in 11.95s`).

### Why we did it
Store owners and staff cannot read raw SQLite tables or JSON APIs during a busy day. A clean web dashboard turns live sensor weights, depletion slopes, and alerts into one visual screen—while the `SIMULATED DATA` banner prevents anyone from mistaking prototype numbers for real store measurements.

### Questions someone might ask me (with simple answers)
1. **Q: Why did we need to add CORS (`CORSMiddleware`) to `backend/app.py`?**
   **A:** Our React webpage runs on port `5173` while FastAPI runs on port `8000`. Browsers block a page on one port from reading data on another port unless the backend explicitly gives permission via CORS headers.

2. **Q: Why does the dashboard show a `SIMULATED DATA` banner at the top and a benchmark note in the weekly report?**
   **A:** Because no physical load cells are installed in a store yet. Labelling everything `SIMULATED` and clearly separating the proposal's `Rs. 216,000/month` Sri Lankan benchmark from our prototype data keeps our academic reporting 100% honest.

---

## Step 15 (Component B): Weekly Price Series & Past-Only Seasonal Baseline

### What we did
- Created `backend/crop_advisory/__init__.py` and `backend/crop_advisory/baseline.py` on the `component-b-crop-advisory` branch.
- Aggregated daily prices from `data/processed/vegetables_srilanka.csv` into Monday-anchored weekly medians (`25,420` weekly rows across all 15 vegetables, 2 markets, 2 price types).
- Built `compute_past_only_baseline(...)` so each week's multi-year seasonal normal price (median, Q25, Q75, and `ratio_to_baseline`) uses **only strictly prior calendar years** (`iso_year < target_year`) within a `+/- 1 week` seasonal window—never future years.
- Added `GET /advisory/baseline` to `backend/app.py` (and `WeeklyBaselinePoint` to `backend/schemas.py`).
- Created `tests/test_baseline.py` (testing hand-calculated medians, zero future leakage, real CSV smoke test, and API endpoint) and ran `pytest -v`.

### Why we did it
Vegetable prices in Sri Lanka rise and fall naturally with the Maha and Yala seasons, so a Rs. 200/kg price might be normal in June yet unusually expensive in April. Computing "what is normal for this week of the year" using *only past years* avoids cheating with future data and prepares the baseline for Step 16's scarcity score.

### Questions someone might ask me (with simple answers)
1. **Q: Why must the seasonal baseline use ONLY past years (`iso_year < target_year`)?**
   **A:** If a 2023 prediction peeked at 2024 or 2025 prices, that would be "data leakage" (cheating on the exam!). Using strictly prior years guarantees our historical backtest in Step 20 is fair and realistic.

2. **Q: Why did we use the median instead of the mean for weekly prices and baselines?**
   **A:** The median is resistant to occasional extreme one-day typos (like the suspected `2017-10-02` low values) and sudden short spikes, giving a steadier picture of the typical price for that week.

---

## Step 16 (Component B): Explainable Scarcity Score (4–8 Weeks Ahead)

### What we did
- Created `backend/crop_advisory/scarcity.py` (`score_scarcity_for_series`, `compute_scarcity_ranking`) to score every vegetable from `0` to `100` using strictly past data up to `as_of_date`:
  - Up to `40` points: current price ratio above the past-only seasonal baseline (`latest_price / baseline_price`)
  - Up to `35` points: excess 4-week price climb faster than the expected seasonal trend
  - Up to `25` points: 4-to-8-week ahead seasonal tightening in prior years
- Generated a plain-English `reason` string and a configurable `scarcity_flag` (`>= 40.0`).
- Added `GET /advisory/scarcity` to `backend/app.py` and `ScarcityForecastItem` to `backend/schemas.py`.
- Created `tests/test_scarcity.py` verifying surging vs. calm crops, zero future data leakage, and the API endpoint; ran `pytest -v` (`29 passed, 1 warning in 19.86s`).

### Why we did it
Farmers wait 4 to 8 weeks between planting and harvesting most vegetables. A simple, transparent `0–100` score that compares recent price momentum against what is normal for the season spots forming supply gaps early—and explains *why* in plain numbers instead of acting like a mystery black box.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we subtract the expected seasonal baseline change from the 4-week price trend?**
   **A:** If a crop normally rises 15% every May as a season ends, a 15% rise isn't a surprise shortage. Comparing against the seasonal baseline trend isolates *unusual* upward pressure.

2. **Q: Why keep the scarcity score a simple 3-part formula instead of a complex black-box model?**
   **A:** Agricultural officers and farmers need to see *why* a crop was flagged (current price vs. seasonal norm, 4-week climb, and 4–8 week outlook). A transparent formula is easy to audit, test in a backtest, and explain.

---

## Step 17 (Component B): Natural-Cycle Constraint Filter (`doa.gov.lk`)

### What we did
- Verified cultivation seasons (`Maha` / `Yala`), districts/zones, and growing durations directly from official Department of Agriculture (`doa.gov.lk`) HORDI crop/variety pages and NAICC Crop Calendar charts—recording every `https://doa.gov.lk/...` source URL in `docs/DATA_SOURCES.md` and marking any unstated details (such as `Lime` or `Brinjal`/`Cabbage` seasons) as `UNKNOWN`.
- Created `backend/crop_advisory/crop_calendar.py` (`CROP_CALENDAR` and `apply_natural_cycle_filter`) and connected `GET /advisory/viable-crops` in `backend/app.py` so the Natural-Cycle Filter runs **after** Step 16's Scarcity Forecast Engine.
- Excluded imported market items (`Big Onion (Imp)`, `Red Onion (Imp)`, `Potato (Imp)`) from local farmer planting options.
- Created `tests/test_crop_calendar.py` and ran `pytest -v`.

### Why we did it
Even if carrots or pumpkins have a high scarcity score, telling a farmer in Anuradhapura to plant cool-climate crops or Yala-only pumpkins during the wrong monsoon would be bad agricultural advice. Checking official Department of Agriculture crop calendars *after* scarcity scoring ensures every suggestion is biologically realistic.

### Questions someone might ask me (with simple answers)
1. **Q: Why did we mark `Lime` and some crop durations/seasons as `UNKNOWN` instead of filling them in from memory?**
   **A:** Our project rules forbid inventing data. Because we only accept verified facts from official `doa.gov.lk` sources, anything not explicitly printed on those official pages is marked `UNKNOWN` so the user can check or supply verified sources.

2. **Q: Why must the Natural-Cycle Filter run *after* the Scarcity Score?**
   **A:** First we learn what the market is running short of (the scarcity ranking), and then we narrow that list to what can safely grow in the farmer's district and season. That keeps market demand and agronomy separate and explainable.

---

## Step 18 (Component B): `SIMULATED` Farmer Profiles & Ranked Crop Suggestions

### What we did
- Added `FarmerProfile`, `CropAdvisory`, and `PlantingOutcome` tables to `backend/models.py` and seeded 5 diverse `SIMULATED` farmer profiles (`Badulla`, `Nuwara Eliya`, `Matale`, `Anuradhapura`, `Hambantota`) in `backend/seed_db.py`.
- Created `backend/crop_advisory/matching.py` (`rank_crops_for_farmer`) to rank the top `2–3` `VIABLE` crops per farmer using market scarcity, irrigation suitability, crop-rotation diversity away from past crops, and land extent fit.
- Marked every suggestion `non_mandatory = True` with plain-English reasons and a HARTI 6666-style `[SIMULATED]` mock SMS string.
- Added `GET /advisory/farmers` and `GET /advisory/farmers/{farmer_id}/recommendations` to `backend/app.py` and schemas to `backend/schemas.py`.
- Created `tests/test_matching.py` and ran `pytest -v`.

### Why we did it
Even among crops that can grow in a district, a rainfed 2.5-acre farm in Anuradhapura has very different needs from an irrigated 0.75-acre plot in Nuwara Eliya, and repeating the exact same crop every season increases soil diseases. Matching gives each farmer 2–3 tailored, optional choices while leaving the final planting decision completely with the farmer.

### Questions someone might ask me (with simple answers)
1. **Q: Why give a crop-rotation bonus when ranking suggestions?**
   **A:** Replanting the exact same crop family (like potatoes or tomatoes) season after season builds up soil pests and bacterial wilt, which DOA explicitly warns against. Rotating crops protects yields while still meeting market demand.

2. **Q: Why are the farmer profiles labelled `SIMULATED` and suggestions marked `non_mandatory = True`?**
   **A:** We have not enrolled real pilot farmers yet, so every farmer record in the prototype is `SIMULATED` for honesty. And per our proposal, advisories are data-informed options—the farmer always keeps full authority over what to plant.

---

## Step 19 (Component B): Crop Advisory Web Page, Mock SMS & Outcome Form

### What we did
- Added `POST /advisory/outcomes` and `GET /advisory/outcomes` to `backend/app.py` (with `PlantingOutcomeCreate` and `PlantingOutcomeRead` in `backend/schemas.py`) so farmers/extension officers can log what was planted and actual harvest yield (`actual_yield_kg`).
- Created `frontend/src/components/CropAdvisoryView.jsx` and added a top tab bar in `frontend/src/App.jsx` (`Shelf Monitoring (A)` | `Crop Advisory (B)`), plus print-friendly `@media print` CSS in `frontend/src/styles.css`.
- Built into the Advisory view: district & farmer (`SIMULATED`) filter, planting month & market selectors, **Cooperative Planting Bulletin** with 2–3 non-mandatory recommendations, HARTI 6666-style Mock SMS preview, official `doa.gov.lk` links, a **Print Cooperative Bulletin** button, DOA Natural-Cycle Filter table, and the **Log Planting Outcome** form.
- Created `tests/test_outcomes.py`, verified `npm run build` (`vite build` in `1.73s`), and ran `pytest -v`.

### Why we did it
Farmers and cooperative collection centres need information in formats they can actually use—a quick SMS summary, a clean printed notice for a cooperative noticeboard, and a way to record what farmers chose to plant and harvest so the advisory improves over future seasons.

### Questions someone might ask me (with simple answers)
1. **Q: Why does the Advisory page include both a Mock SMS box and a Printable Cooperative Bulletin?**
   **A:** Not every farmer checks a web app daily. As planned in Section 5.2 of the proposal, our advisory supports low-bandwidth SMS-style alerts and printed bulletins for cooperative collection centres alongside the web dashboard.

2. **Q: What is the purpose of the "Log Planting Outcome" form?**
   **A:** Recording what crop a farmer actually planted and how much they harvested closes the feedback loop, so future seasons can measure engagement and refine the seasonal baseline.

---

## Step 20 (Component B): Leak-Free Historical Backtest (`docs/EVALUATION.md`)

### What we did
- Defined the ground-truth surge rule **before** testing: at week `t`, a surge occurs if the 4-to-8-week forward realised wholesale median is `>= 1.50x` (`+50%`) of the past-only 4–8 week seasonal baseline.
- Created `backend/crop_advisory/backtest.py` and ran a walk-forward backtest using strictly past data (`<= t`) across `9,928` `(Item, Market, Week)` points in `data/processed/vegetables_srilanka.csv` (zero `SIMULATED` data).
- Saved the full results honestly in `docs/EVALUATION.md`:
  - **Scarcity Flag (`score >= 40`):** `Precision = 0.681`, `Recall = 0.662`, `F1 = 0.672`, `False Alarm Rate = 0.334`
  - **Naive Seasonal Baseline (`ratio >= 1.50x`):** `Precision = 0.730`, `Recall = 0.690`, `F1 = 0.709`, `False Alarm Rate = 0.275`
- Created `tests/test_backtest.py` and ran `pytest -v`.

### Why we did it
Testing on real historical data tells us whether our scarcity score actually beats a simple rule-of-thumb (`Naive Seasonal Baseline`). Reporting honestly that the naive baseline beat our prototype score (`0.709` vs `0.672` F1) shows real scientific integrity and points directly to future improvements (such as inflation-adjusting nominal LKR baselines).

### Questions someone might ask me (with simple answers)
1. **Q: Why did the simpler Naive Seasonal Baseline beat our Scarcity Flag in the backtest?**
   **A:** Sri Lanka had strong food inflation between 2016 and 2024, so prices often stayed `>= 1.50x` older nominal baselines for months at a time. Checking the current price ratio directly (`Naive`) captured that persistence, while our extra trend points added false alarms (`33.4%` vs `27.5%`).

2. **Q: Why must we define the `1.50x` surge threshold *before* running the backtest and never include `SIMULATED` data?**
   **A:** Changing thresholds after seeing test scores is cheating ("p-hacking"), and `SIMULATED` retail sensors are pretend data—backtesting only on real historical prices proves how the forecast behaves in the real world.

---

### Step 21: Component A -> Component B Anonymised Signal (`SIMULATED`) & Merge to `main`

**What we did:**
- Created `backend/crop_advisory/demand_signal.py` to average retail shelf depletion rates by produce item across sensors, stripping all store, aisle, shelf, and sensor IDs and tagging every output with `label="SIMULATED"` and `is_simulated=1`.
- Wired this optional `SIMULATED` retail demand boost (capped at `+10.0` points) into `score_scarcity_for_series`, `compute_scarcity_ranking`, `GET /advisory/demand-signal`, `GET /advisory/scarcity`, `GET /advisory/farmers/{farmer_id}/recommendations`, and the Component B UI in `frontend/src/components/CropAdvisoryView.jsx`.
- Verified via `tests/test_integration_signal.py` that `backend/crop_advisory/backtest.py` never imports or uses any simulated demand signal.
- Built the frontend, ran the full test suite on `component-b-crop-advisory`, merged `component-b-crop-advisory` into `main`, and re-ran all tests on `main`.

**Why:**
- Linking retail demand speed to farm planting advisories helps farmers spot rising demand early, while anonymising store/shelf IDs protects shop privacy and excluding `SIMULATED` sensor data from historical backtesting keeps scientific accuracy honest.

**2 Beginner Q&As:**
1. **Q: Why does Component B only receive product-level averages from Component A instead of individual store and shelf readings?**
   **A:** Farmers only need to know overall market demand for a vegetable (like "Carrots are selling faster than normal"), not which specific supermarket aisle sold them—stripping store and shelf IDs protects store privacy cleanly.
2. **Q: Why does the Component B dashboard show a `SIMULATED` badge on the retail demand table and keep it out of historical backtests?**
   **A:** Because our retail sensors are still a software simulation rather than real store hardware, we must label the signal clearly and never let pretend sensor numbers alter real historical price backtests.

---

### Step 22: Simple Owner Login (Hashed Passwords) & Windows `README.md`

**What we did:**
- Added `OwnerAccount` in `backend/models.py` and salted `scrypt` password hashing (`hashlib.scrypt` + random 16-byte salt + `hmac.compare_digest` + HMAC-signed bearer tokens) in `backend/auth.py`.
- Added `/auth/login`, `/auth/register`, `/auth/me`, and protected `/owner/summary` in `backend/app.py`, plus seeded the prototype `owner` account cleanly in `backend/seed_db.py`.
- Added `frontend/src/components/OwnerLoginView.jsx` and wired session sign-in / sign-out in `frontend/src/App.jsx`.
- Wrote `tests/test_auth.py` verifying hashes never contain plain text, invalid logins return `401`, and valid tokens unlock owner routes, plus created `README.md` with exact Windows PowerShell setup and run commands.

**Why:**
- Store dashboards should not expose inventory operations without an owner sign-in, and hashing passwords with a unique random salt protects accounts even if the SQLite database file is inspected. A clear `README.md` lets anyone reproduce the prototype cleanly on Windows.

**2 Beginner Q&As:**
1. **Q: Why do we store a salted `scrypt` hash in the database instead of saving the password directly?**
   **A:** If someone copies `food_waste.db`, they only see a scrambled one-way fingerprint (`scrypt$salt$hash`), not the real password—and adding a unique random salt means even two owners with the same password look completely different in the database.
2. **Q: Why does `verify_password` use `hmac.compare_digest` instead of `==`?**
   **A:** A normal `==` comparison stops early at the first mismatched letter, which can leak timing clues; `compare_digest` checks the whole string in constant time so attackers cannot guess hashes letter by letter.

---

### Step 23: Complete Project Documentation Suite

**What we did:**
- Updated `docs/REQUIREMENTS.md`, `docs/DESIGN.md`, `docs/TEST_REPORT.md` (adding all 43 passing tests across 14 files), and `docs/EVALUATION.md` (confirming A -> B signal isolation) using only verified facts and outputs in the repository.
- Created `docs/USER_GUIDE.md`, `docs/TRAINING_GUIDE.md` (covering Store Owner, Retail Staff, and Farmer/Extension training), `docs/HARDWARE_PLAN.md` (ESP32, load cell, HX711, GSM marked `NOT YET BUILT`), and `docs/FINAL_REPORT.md` with a full requirement-to-test traceability matrix.

**Why:**
- Clear, honest documentation proves every requirement maps cleanly to working code and passing tests while strictly separating what is implemented in software (`[Prototype]`) from physical hardware and field trials (`[Future Work]`).

**2 Beginner Q&As:**
1. **Q: What is a traceability table in `docs/FINAL_REPORT.md`, and why do reviewers look for it?**
   **A:** It is a checklist connecting every goal from the project proposal to the exact Python/React code that implements it and the exact `pytest` test proving it works, showing nothing was missed or made up.
2. **Q: Why is `docs/HARDWARE_PLAN.md` marked `NOT YET BUILT` even though the API accepts sensor readings?**
   **A:** Because our current readings come from a Python simulator rather than physical load-cell wiring; keeping hardware clearly marked as future work prevents mistaking a software prototype for a physical field device.

---

### Step 24: Draft Research Paper (`paper/paper.md`)

**What we did:**
- Fact-checked figures and tables in `Food_Wastage_Project_Proposal.pdf` against source tables, catching and documenting that switching to plastic crates reduces losses by `29.7%` for Banana, `41.8%` for Papaya, `45.1%` for Mukunuwenna, `53.9%` for Long Bean, and `54.1%` for Tomato—rather than `60–75%` for every crop.
- Drafted `paper/paper.md` covering `Abstract`, `Introduction`, `Related Work`, `Methodology`, `Implementation`, `Evaluation`, `Limitations`, `Conclusion and Future Work`, and `References` using only verified repository metrics (`43` passing tests, `129,232` price rows, `9,928`-point backtest where Naive `ratio >= 1.50x` outperformed the prototype scarcity score).
- Tagged unverified external literature links `UNVERIFIED` without inventing any URLs, and claimed zero physical hardware or field-pilot waste-reduction results.

**Why:**
- Academic integrity requires reporting what tests and historical backtests actually showed—including weaknesses and checked table discrepancies—so readers and examiners can verify every number independently.

**2 Beginner Q&As:**
1. **Q: Why did we verify `(26.54 - 18.65) / 26.54 = 29.7%` for Banana instead of repeating the proposal's `60–75%` sentence?**
   **A:** Even well-written proposals can over-generalize in summary bullets; checking raw table numbers prevented copying an inaccurate `60–75%` claim into our paper.
2. **Q: Why do references in `paper/paper.md` say `UNVERIFIED`?**
   **A:** Because AI assistants must never invent or blindly trust secondary citations—marking them `UNVERIFIED` reminds you to open and confirm each original journal article or official report yourself before submission.

---

### Step 25: Final Clean-Copy Check & Viva Prep (`docs/VIVA_PREP.md`)

**What we did:**
- Tested `README.md` from a fresh `git clone` in a temporary folder (`pip install -r requirements.txt`, `backend.seed_db`, `npm install`, `npm run build`, and `43` passing `pytest` tests inside the clean clone).
- Caught and fixed a real ordering bug in `README.md` during the clean-clone test: `simulator.sensor_sim` posts HTTP readings to `http://127.0.0.1:8000`, so starting `uvicorn` MUST come before running `simulator.sensor_sim`.
- Re-ran `.\.venv\Scripts\pytest.exe -v` (`43 passed, 1 warning in 60.29s`) and `npm run build` (`31 modules`, `1.84s`) on `main`.
- Created `docs/VIVA_PREP.md` listing everything still unfinished/`[Future Work]` honestly alongside 25 likely viva questions and beginner-friendly answers tied directly to the codebase.

**Why:**
- Testing from a fresh clean copy proves no hidden local files are needed to run the project, and a pre-defense Q&A guide helps you explain every file, formula, bug fix, and honest limitation with confidence.

**2 Beginner Q&As:**
1. **Q: Why test `README.md` from a brand-new `git clone` when tests already passed in the main workspace?**
   **A:** Your working folder might contain extra untracked databases, caches, or forgotten packages. Cloning fresh and following `README.md` step by step immediately exposed our swapped `uvicorn` / `simulator` instruction order!
2. **Q: Why does a viva prep file include weak backtest numbers and unfinished hardware instead of hiding them?**
   **A:** Examiners respect engineering honesty: knowing *why* multi-year inflation helped a simple naive baseline outperform a prototype score—and clearly labelling hardware as `NOT YET BUILT`—shows deeper mastery than overclaiming.




















