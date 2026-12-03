# User Guide — Smart Food Wastage Management System (Software Prototype)

> **Prototype Notice:** Sensor readings, stores, alerts, farmer profiles, and the retail-to-farm demand signal are **SIMULATED**. Wholesale/retail price histories (`data/processed/vegetables_srilanka.csv`) and Department of Agriculture (`doa.gov.lk`) crop calendars are real datasets.

---

## 1. Starting the Application (Windows PowerShell)

1. Follow [`README.md`](../README.md) to activate `.venv` and seed the database (`.\.venv\Scripts\python.exe -m backend.seed_db`).
2. Start the FastAPI backend (`.\.venv\Scripts\uvicorn.exe backend.app:app --reload`) on `http://127.0.0.1:8000`.
3. Optionally run `.\.venv\Scripts\python.exe -m simulator.sensor_sim` to generate fresh 5-minute `SIMULATED` sensor streams.
4. Start the React frontend (`Set-Location frontend; npm run dev`) and open **`http://127.0.0.1:5173`**.

---

## 2. Signing In as Store Owner

1. On the **Store Owner Sign-In** page (`OwnerLoginView.jsx`), enter your username and password.
2. For the seeded prototype account, click **Fill demo credentials** (`owner` / `owner123`) and press **Sign In**.
3. Once authenticated, the top header displays **`Owner: owner`** and a **Sign Out** button.

---

## 3. Using Component A — Shelf Monitoring Tab

1. **KPI Summary Cards:** View *Active Sensors*, *Total Stock Weight (kg)*, *Estimated Units*, *Reorder Suggestions*, and *Spoilage-Risk Flags*.
2. **Store > Aisle > Shelf Drill-Down:** Filter the live shelf table by Store, Aisle, or Shelf (`shelf_code`).
3. **Inspect Depletion Curve:** Click any sensor row in the live stock table to plot its weight history in **Depletion Curve Chart**, alongside current stock, depletion rate (`g/hr`), and projected stock-out time.
4. **Evaluate Alerts:** Click **Evaluate Alerts** in the header (`POST /analytics/alerts/evaluate`). Any reorder suggestions or spoilage-risk flags appear under **Alerts (Manual Approval Only)** with plain-English reasons and mock SMS previews. Alerts **never place automatic orders**.
5. **Weekly Wastage & Store Aggregation Report:** Scroll to the bottom table to see store-wide product totals (`kg`, units, and average depletion rate) clearly marked **`SIMULATED`**.

---

## 4. Using Component B — Crop Advisory Tab

1. Click **Crop Advisory (B)** in the header tab bar.
2. **Filter Controls:** Choose a **District**, **Farmer Profile (`SIMULATED`)**, **Target Planting Month (`January`–`December`)**, and **Reference Market (`Dambulla` or `Pettah`)**.
3. **Ranked Suggestions (Non-Mandatory):** Inspect the top 2–3 viable crop options, showing the Scarcity Score (0–100), Match Score, DOA growing duration, explanation, mock SMS advisory text, and clickable `doa.gov.lk` reference links.
4. **Print Cooperative Bulletin:** Click **Print Cooperative Bulletin** to print a clean cooperative handout using the browser's print dialog (`no-print` controls hide automatically).
5. **Anonymised Retail Demand Signal:** View the **Component A -> B Retail Demand Signal (Anonymised, SIMULATED)** table showing product-level depletion ratios without any store or shelf identifiers. Note that `SIMULATED` retail demand is excluded from `docs/EVALUATION.md` historical backtests.
6. **Log Planting Outcome (Feedback Loop):** Fill in **Planted Crop**, **Planted Date**, optional **Actual Yield (kg)**, and **Notes**, then click **Save Outcome (SIMULATED)** to record feedback under **Logged Outcomes**.
7. **DOA Natural-Cycle Filter Results:** Review every evaluated crop's `VIABLE`, `NOT_VIABLE`, or `UNKNOWN` status and agronomic reason.
