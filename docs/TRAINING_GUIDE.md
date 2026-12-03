# Training Guide — Owner, Retail Staff, and Farmer Users

This guide outlines simple, practical training steps for the three main user groups of the **Smart Food Wastage Management System** (covering the current software prototype and operational habits needed for future deployment).

---

## 1. Retail Store Owner Training

**Goal:** Monitor shelf stock health, review alerts with human judgment, and protect store data.

1. **Signing In & Protecting Credentials:**
   - Sign in on the **Store Owner Sign-In** page (`owner` / `owner123` for the `SIMULATED` prototype). Always click **Sign Out** on shared store computers.
   - Change default passwords before any live pilot (`backend/auth.py` stores salted `scrypt` hashes only).
2. **Reading Alerts Safely (Human Approval Always Required):**
   - **`REORDER_SUGGESTION`:** Means projected stock-out (`hours_until_stockout`) is sooner than the supplier's delivery lead time plus any configured buffer. Verify physical shelf appearance and supplier pricing before ordering—the system **never** places orders automatically.
   - **`SPOILAGE_RISK`:** Means items are selling noticeably slower than expected (`expected_sales_rate_g_per_hr`), especially soft fruits like bananas (`category="soft_fruit"`). Consider markdowns, bundle promotions, or moving older stock to the front before spoilage sets in.
3. **Understanding `SIMULATED` vs. Real Data:**
   - In prototype mode, shelf readings and weekly reports carry the **`SIMULATED`** badge and must not be reported as real financial savings.
4. **Privacy of Component A -> B Signal:**
   - Only product-level average sales speed (`demand_signal.py`) leaves Component A—store names, aisle numbers, and shelf codes are stripped before Component B sees anything.

---

## 2. Retail Store Staff Training (Shelf & Restock Operations)

**Goal:** Keep tray weights clean and accurate so depletion calculations remain trustworthy.

1. **One Produce Item per Tray (`qr_rfid_tag`):**
   - Each monitored shelf (`S1-TRAY-01`, `S1-TRAY-02`, etc.) is mapped to one specific product (`unit_weight_g`). Never place two different vegetables on the same tray, or mix heavy non-produce containers onto it.
2. **Restocking Discipline:**
   - When restocking a tray, place fresh batches cleanly in one continuous restock rather than piecemeal nudges over 30 minutes.
   - The Consumption-Rate Engine (`backend/depletion.py`) automatically ignores upward weight jumps (`w_curr > w_prev`) so restocks do not distort sales rates.
3. **Recognizing Sensor Gaps & `"insufficient data"`:**
   - Intervals longer than `max_gap_hours = 2.0` (e.g., overnight store closure or Wi-Fi/power outage) are automatically skipped so zero-sales overnight hours do not dilute daytime sales speed.
   - When a shelf is newly stocked and has fewer than `2` valid depleting intervals, the dashboard displays `"insufficient data"` instead of guessing.
4. **Future Physical Hardware Routine (`[Future Work]`):**
   - When real ESP32 + HX711 trays are installed later, zero/tare empty crates at shift start and visually confirm weight matches manual scale checks during the planned 2-week parallel validation run.

---

## 3. Farmer & Agricultural Extension Officer Training

**Goal:** Use 4–8 week market advisories alongside local farming knowledge without treating suggestions as orders.

1. **Suggestions Are Advisory Only (`non_mandatory = true`):**
   - Component B ranks **2 to 3 viable crops** per farmer based on past-only price trends, District & `Maha`/`Yala` suitability (`doa.gov.lk`), land size, irrigation, and crop rotation (`past_crops`). Farmers always make the final planting decision.
2. **Reading Suitability Tags (`VIABLE`, `NOT_VIABLE`, `UNKNOWN`):**
   - **`VIABLE`:** Confirmed compatible with your district and target month in our verified DOA calendar.
   - **`NOT_VIABLE`:** Excluded due to climate/district or sowing season constraints (e.g., highland crops in hot dry lowlands).
   - **`UNKNOWN`:** Verified calendar rule is missing for that crop/district—check with your local Agricultural Instructor (`AI`) and verify via the printed **`doa.gov.lk`** reference links before sowing.
3. **Using Mock SMS Bulletins & Cooperative Printouts:**
   - Farmers without web access can read short 160-character SMS summaries or printed bulletins generated from **Print Cooperative Bulletin**.
4. **Recording Planting Outcomes:**
   - After sowing/harvesting, use the **Log Planting Outcome** form (`Planted Crop`, `Planted Date`, `Actual Yield (kg)`, `Notes`) so future cooperative reviews know which recommendations succeeded locally.
