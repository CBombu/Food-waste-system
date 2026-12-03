# Hardware Integration Plan (`NOT YET BUILT` — Future Work)

> **Status: `NOT YET BUILT` (Planned Future Hardware Phase Only)**
> No physical load cells, microcontrollers, PCBs, or GSM modems have been built or tested in this repository. All Component A readings in this software prototype come from the Python software simulator ([`simulator/sensor_sim.py`](../simulator/sensor_sim.py)) and are labelled `SIMULATED`.

---

## 1. Planned Hardware Node Bill of Materials (Per Shelf Tray)

Consistent with `Food_Wastage_Project_Proposal.pdf` (Section 5) and `docs/REQUIREMENTS.md` (`FR-22`, `NFR-07`, < USD 10 target per node in bulk):

| Subsystem | Planned Component | Role in Future Field Deployment |
|---|---|---|
| **Microcontroller & Wi-Fi** | ESP32 Dev Module | Reads weight every 5 minutes, formats JSON payload, sleeps between samples, connects via store Wi-Fi |
| **Weight Sensor** | 5–20 kg Strain-Gauge Load Cell | Measures gross crate/tray weight (`weight_g`) continuously |
| **ADC Amplifier** | HX711 24-bit Load Cell Amplifier | Converts millivolt bridge signals from the load cell into stable gram readings for the ESP32 |
| **Connectivity Fallback** | GSM / GPRS Module (e.g., SIM800L, shared or per gateway) | Fallback upload path when supermarket aisle Wi-Fi drops out |
| **Shelf Identity Tag** | Printed QR / Passive RFID Sticker (`Shelf.qr_rfid_tag`) | Binds each physical tray (`S1-TRAY-01`, etc.) to a registered `sensor_id` and `Product` |
| **Enclosure & Power** | Food-safe splash-resistant tray mount + 5V USB/DC supply | Protects electronics from misting/washdowns in vegetable and fruit aisles |

---

## 2. Software Interface Readiness (Already Built in Prototype)

When physical ESP32 nodes are built later, they can plug straight into the existing FastAPI endpoint without redesigning the backend:

- **Target Endpoint:** `POST /readings` ([`backend/app.py`](../backend/app.py))
- **Expected JSON Payload:**
  ```json
  {
    "sensor_id": "ESP32-STORE01-T01",
    "timestamp": "2026-12-03T09:15:00Z",
    "weight_g": 8450.0,
    "is_simulated": 0
  }
  ```
- **Server-Side Guards Already Active:**
  - Rejects unregistered `sensor_id` (`404 Not Found`)
  - Rejects negative `weight_g` (`422 Unprocessable Entity` + DB `CheckConstraint`)
  - Rejects duplicate `(sensor_id, timestamp)` (`409 Conflict` + DB `UniqueConstraint`)
  - Rejects future timestamps (`> now + 5s`)

---

## 3. Planned Bench Calibration & Parallel Pilot Steps (`NOT YET BUILT`)

Before relying on any live hardware readings:
1. **Zero/Tare & Known-Weight Calibration:** Record zero offset (`tare`) with empty crate, then calibrate `SCALE_FACTOR` in firmware using certified 1 kg, 5 kg, and 10 kg test weights across corners of the shelf tray.
2. **Drift & Thermal Check:** Log static 2 kg load over 24 hours in store temperature conditions to verify HX711 creep stays below 1 produce unit weight (`unit_weight_g`, e.g., `< 50 g`).
3. **2-Week Parallel Validation:** Run physical sensors alongside manual scale/stock counts (`[Future Work]`, `FR-24`) before using hardware alerts for store replenishment decisions.
