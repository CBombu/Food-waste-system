# Smart Food Wastage Management System (Software Prototype)

A software prototype connecting **Component A (Retail Shelf Weight Monitoring & Alerting)** and **Component B (Predictive Crop Advisory for Sri Lankan Farmers)**.

> **Prototype & Simulation Notice**
> - **Real Data:** Historical Sri Lankan wholesale & retail vegetable prices (`vegetablesSriLanka` / CBSL reports in `data/`) and Department of Agriculture (`doa.gov.lk`) crop calendars.
> - **SIMULATED Data:** Shelf weight sensor streams (ESP32 + load cell simulation in Python), store profiles, mock SMS/email alert payloads, farmer profiles, and Component A -> B aggregated demand signals are all software-simulated and clearly tagged `SIMULATED`.
> - **Future Work:** Physical ESP32/HX711/load-cell/GSM hardware is not yet built. No real-store waste reduction or field-trial outcomes are claimed.

---

## Key Features

- **Component A (Shelf Monitoring & Spoilage/Reorder Alerts)**
  - FastAPI REST API + SQLite database via SQLAlchemy (`Store -> Aisle -> Shelf -> Sensor -> Reading`).
  - Python sensor simulator (`simulator/sensor_sim.py`) generating 5-minute tray weight streams with normal depletion, restocks, offline gaps, spoilage slow-sales, and bad-value rejection checks.
  - Consumption-rate engine ignoring upward restock jumps and long overnight gaps, plus configurable reorder and spoilage alerts (manual owner confirmation only—never auto-orders).
- **Component B (Predictive Crop Advisory)**
  - Past-only seasonal price baselines (`backend/crop_advisory/baseline.py`) and explainable 0–100 4-to-8-week scarcity scoring (`backend/crop_advisory/scarcity.py`).
  - Natural-cycle DOA crop-calendar constraint filter (`backend/crop_advisory/crop_calendar.py`) checking district suitability, sowing months, growing duration, and official `doa.gov.lk` references.
  - Ranked 2–3 crop recommendations per farmer (`backend/crop_advisory/matching.py`), mock SMS bulletins, printable advisory reports, and planting outcome logging.
  - Leak-free historical walk-forward backtest (`backend/crop_advisory/backtest.py`, results in `docs/EVALUATION.md`) keeping all `SIMULATED` sensor signals strictly excluded.
- **Anonymised Component A -> B Integration & Owner Login**
  - Product-level aggregated depletion signal (`backend/crop_advisory/demand_signal.py`) strips all store, aisle, shelf, and sensor IDs and marks outputs `SIMULATED`.
  - Store owner authentication (`backend/auth.py`) using salted `scrypt` password hashes (`hashlib.scrypt`) and HMAC-signed bearer tokens.

---

## Prerequisites (Windows 11)

- **Python 3.11+** (`python --version`)
- **Node.js 20+** and `npm` (`node --version`, `npm --version`)
- **Git** (`git --version`)

---

## Exact Windows PowerShell Setup & Run Steps

Open **PowerShell** inside the project root (`d:\sliit\intern\food-waste-system` or your cloned folder):

### 1. Create & Activate Python Virtual Environment, Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Initialize the SQLite Database & Seed `SIMULATED` Demo Data

```powershell
.\.venv\Scripts\python.exe -m backend.seed_db
```

This creates `data\food_waste.db` with the seeded prototype store, shelves, sensors, 5 `SIMULATED` farmer profiles, and the default owner account (`owner` / `owner123`).

### 3. Start the Backend API Server (Terminal 1)

```powershell
.\.venv\Scripts\uvicorn.exe backend.app:app --reload
```

- FastAPI server: `http://127.0.0.1:8000`
- Interactive API docs (Swagger): `http://127.0.0.1:8000/docs`

### 4. (Optional) Generate Simulated 5-Minute Shelf Sensor Streams (Terminal 2)

While the backend server is running in Terminal 1, run the sensor simulator to stream realistic depletion, restock, and spoilage patterns into `POST /readings`:

```powershell
.\.venv\Scripts\python.exe -m simulator.sensor_sim
```

### 5. Install & Start the React Frontend Dashboard (Terminal 2)

Open a second PowerShell window in the project root:

```powershell
Set-Location frontend
npm install
npm run dev
```

- Open your browser at `http://127.0.0.1:5173`
- Sign in on the **Store Owner Sign-In** screen with the seeded prototype account:
  - **Username:** `owner`
  - **Password:** `owner123` (stored in SQLite as a salted `scrypt` hash; click **Fill demo credentials** or type it manually)

---

## Running Tests & Historical Backtest

Run all Python unit, API, integration, and auth tests from the project root:

```powershell
.\.venv\Scripts\pytest.exe -v
```

Run the leak-free Component B historical backtest (real price data only, no `SIMULATED` sensor signals):

```powershell
.\.venv\Scripts\python.exe -m backend.crop_advisory.backtest
```

Build the React frontend for production verification:

```powershell
Set-Location frontend
npm run build
```

---

## Project Structure

- `backend/` — FastAPI application, SQLAlchemy models, `scrypt` owner authentication, depletion & alert engines, database seeding, and `crop_advisory/` modules
- `simulator/` — Python `SIMULATED` ESP32 shelf weight sensor generator (`sensor_sim.py`)
- `frontend/` — React (Vite) owner dashboard for Shelf Monitoring (A) and Crop Advisory (B)
- `data/` — Raw and processed Sri Lankan vegetable price datasets and local SQLite database (`food_waste.db`)
- `tests/` — `pytest` unit, API, scenario, backtest, integration-signal, and auth test suites
- `docs/` — Requirements, Data Quality, Design, Data Dictionary, Data Sources, Evaluation, Test Report, and Learning Log
