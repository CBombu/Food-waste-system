import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertIcon } from "./components/AlertIcon.jsx";
import { CropAdvisoryView } from "./components/CropAdvisoryView.jsx";
import { DepletionChart } from "./components/DepletionChart.jsx";
import { OwnerLoginView } from "./components/OwnerLoginView.jsx";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

function formatTimestamp(isoStr) {
  if (!isoStr) return "—";
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleString();
}

function parseMockSms(payloadText) {
  if (!payloadText) return null;
  try {
    return JSON.parse(payloadText).sms_text || null;
  } catch {
    return payloadText;
  }
}

export default function App() {
  const [authToken, setAuthToken] = useState(() => sessionStorage.getItem("owner_token") || "");
  const [owner, setOwner] = useState(null);
  const [authChecking, setAuthChecking] = useState(() => Boolean(sessionStorage.getItem("owner_token")));
  const [activeTab, setActiveTab] = useState("shelf");
  const [stockList, setStockList] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [report, setReport] = useState(null);
  const [readings, setReadings] = useState([]);
  const [selectedStore, setSelectedStore] = useState("ALL");
  const [selectedAisle, setSelectedAisle] = useState("ALL");
  const [selectedShelf, setSelectedShelf] = useState("ALL");
  const [selectedSensorId, setSelectedSensorId] = useState("");
  const [lastUpdated, setLastUpdated] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleSignOut = useCallback(() => {
    sessionStorage.removeItem("owner_token");
    setAuthToken("");
    setOwner(null);
  }, []);

  const handleLoginSuccess = useCallback((token, ownerProfile) => {
    sessionStorage.setItem("owner_token", token);
    setAuthToken(token);
    setOwner(ownerProfile);
    setAuthChecking(false);
  }, []);

  useEffect(() => {
    if (!authToken) {
      setAuthChecking(false);
      setOwner(null);
      return;
    }
    let active = true;
    setAuthChecking(true);
    fetch(`${API_BASE}/auth/me`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((profile) => {
        if (!active) return;
        if (profile) {
          setOwner(profile);
        } else {
          handleSignOut();
        }
      })
      .catch(() => {
        if (active) handleSignOut();
      })
      .finally(() => {
        if (active) setAuthChecking(false);
      });
    return () => {
      active = false;
    };
  }, [authToken, handleSignOut]);

  const fetchDashboard = useCallback(async () => {
    if (!owner) return;
    setLoading(true);
    setErrorMsg("");
    try {
      const [stockRes, alertsRes, reportRes] = await Promise.all([
        fetch(`${API_BASE}/analytics/stock`),
        fetch(`${API_BASE}/analytics/alerts`),
        fetch(`${API_BASE}/analytics/weekly-report`),
      ]);
      if (!stockRes.ok || !alertsRes.ok || !reportRes.ok) {
        throw new Error("Backend returned an error. Ensure FastAPI is running on port 8000.");
      }
      const [stockData, alertsData, reportData] = await Promise.all([
        stockRes.json(),
        alertsRes.json(),
        reportRes.json(),
      ]);
      setStockList(stockData);
      setAlerts(alertsData);
      setReport(reportData);
      setLastUpdated(new Date().toLocaleString());
      setSelectedSensorId((prev) => prev || (stockData[0]?.sensor_id ?? ""));
    } catch (err) {
      setErrorMsg(err.message || "Could not connect to backend API.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (owner) {
      fetchDashboard();
    }
  }, [owner, fetchDashboard]);

  useEffect(() => {
    if (!owner || !selectedSensorId) return;
    let active = true;
    fetch(`${API_BASE}/readings?sensor_id=${encodeURIComponent(selectedSensorId)}&limit=100`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => {
        if (active) setReadings(data);
      })
      .catch(() => {
        if (active) setReadings([]);
      });
    return () => {
      active = false;
    };
  }, [selectedSensorId, lastUpdated]);

  const handleEvaluateAlerts = async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      const res = await fetch(`${API_BASE}/analytics/alerts/evaluate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      if (!res.ok) throw new Error("Failed to evaluate alerts.");
      await fetchDashboard();
    } catch (err) {
      setErrorMsg(err.message || "Error evaluating alerts.");
      setLoading(false);
    }
  };

  const stores = useMemo(() => [...new Set(stockList.map((s) => s.store_name))], [stockList]);
  const aisles = useMemo(() => {
    const base =
      selectedStore === "ALL" ? stockList : stockList.filter((s) => s.store_name === selectedStore);
    return [...new Set(base.map((s) => s.aisle_name))];
  }, [stockList, selectedStore]);
  const shelves = useMemo(() => {
    let base = stockList;
    if (selectedStore !== "ALL") base = base.filter((s) => s.store_name === selectedStore);
    if (selectedAisle !== "ALL") base = base.filter((s) => s.aisle_name === selectedAisle);
    return [...new Set(base.map((s) => s.shelf_code))];
  }, [stockList, selectedStore, selectedAisle]);

  const filteredStock = useMemo(() => {
    return stockList.filter((s) => {
      if (selectedStore !== "ALL" && s.store_name !== selectedStore) return false;
      if (selectedAisle !== "ALL" && s.aisle_name !== selectedAisle) return false;
      if (selectedShelf !== "ALL" && s.shelf_code !== selectedShelf) return false;
      return true;
    });
  }, [stockList, selectedStore, selectedAisle, selectedShelf]);

  const selectedSensor = useMemo(
    () => stockList.find((s) => s.sensor_id === selectedSensorId) || filteredStock[0] || null,
    [stockList, selectedSensorId, filteredStock]
  );

  return (
    <div>
      <div className="sim-banner no-print" role="status">
        <span className="sim-pill">SIMULATED DATA</span>
        <span>
          Software prototype mode: sensor streams and farmer profiles are SIMULATED; wholesale
          prices and DOA crop calendars are real datasets.
        </span>
      </div>

      <div className="container">
        {authChecking ? (
          <section className="card">Checking owner session...</section>
        ) : !owner ? (
          <>
            <header className="header no-print">
              <div>
                <h1>Smart Food Wastage Management Platform</h1>
                <p className="subtitle">
                  Component A (Shelf Monitoring) &amp; Component B (Predictive Crop Advisory)
                </p>
              </div>
            </header>
            <OwnerLoginView apiBase={API_BASE} onLoginSuccess={handleLoginSuccess} />
          </>
        ) : (
          <>
        <header className="header no-print">
          <div>
            <h1>Smart Food Wastage Management Platform</h1>
            <p className="subtitle">
              Component A (Shelf Monitoring) &amp; Component B (Predictive Crop Advisory)
            </p>
          </div>
          <div className="header-actions">
            <span className="badge badge-ok" title={owner.full_name}>
              Owner: {owner.username}
            </span>
            <button type="button" className="btn-secondary" onClick={handleSignOut}>
              Sign Out
            </button>
            <div className="tab-bar" role="tablist">
              <button
                type="button"
                className={activeTab === "shelf" ? "btn-primary" : "btn-secondary"}
                onClick={() => setActiveTab("shelf")}
              >
                Shelf Monitoring (A)
              </button>
              <button
                type="button"
                className={activeTab === "advisory" ? "btn-primary" : "btn-secondary"}
                onClick={() => setActiveTab("advisory")}
              >
                Crop Advisory (B)
              </button>
            </div>
            {activeTab === "shelf" && (
              <>
                <span className="last-updated">Last updated: {lastUpdated || "Loading..."}</span>
                <button className="btn-secondary" onClick={fetchDashboard} disabled={loading}>
                  {loading ? "Refreshing..." : "Refresh"}
                </button>
                <button className="btn-primary" onClick={handleEvaluateAlerts} disabled={loading}>
                  Evaluate Alerts
                </button>
              </>
            )}
          </div>
        </header>

        {activeTab === "advisory" ? (
          <CropAdvisoryView apiBase={API_BASE} />
        ) : (
          <>
            {errorMsg && <div className="error-box">{errorMsg}</div>}

        <section className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Active Sensors</div>
            <div className="kpi-value">{report?.active_sensors ?? stockList.length}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Total Stock Weight</div>
            <div className="kpi-value">{report ? `${report.total_stock_kg} kg` : "—"}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Estimated Units</div>
            <div className="kpi-value">{report?.total_estimated_units ?? "—"}</div>
          </div>
          <div className="kpi-card kpi-warn">
            <div className="kpi-label">Reorder Suggestions</div>
            <div className="kpi-value">{report?.reorder_suggestions_count ?? 0}</div>
          </div>
          <div className="kpi-card kpi-danger">
            <div className="kpi-label">Spoilage-Risk Flags</div>
            <div className="kpi-value">{report?.spoilage_risk_count ?? 0}</div>
          </div>
        </section>

        <section className="card">
          <h2 className="card-title">Store &gt; Aisle &gt; Shelf Drill-Down</h2>
          <div className="drilldown-bar">
            <div className="filter-group">
              <label htmlFor="store-select">Store</label>
              <select
                id="store-select"
                value={selectedStore}
                onChange={(e) => {
                  setSelectedStore(e.target.value);
                  setSelectedAisle("ALL");
                  setSelectedShelf("ALL");
                }}
              >
                <option value="ALL">All Stores</option>
                {stores.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div className="filter-group">
              <label htmlFor="aisle-select">Aisle</label>
              <select
                id="aisle-select"
                value={selectedAisle}
                onChange={(e) => {
                  setSelectedAisle(e.target.value);
                  setSelectedShelf("ALL");
                }}
              >
                <option value="ALL">All Aisles</option>
                {aisles.map((a) => (
                  <option key={a} value={a}>
                    {a}
                  </option>
                ))}
              </select>
            </div>
            <div className="filter-group">
              <label htmlFor="shelf-select">Shelf</label>
              <select
                id="shelf-select"
                value={selectedShelf}
                onChange={(e) => setSelectedShelf(e.target.value)}
              >
                <option value="ALL">All Shelves</option>
                {shelves.map((sh) => (
                  <option key={sh} value={sh}>
                    {sh}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </section>

        <section className="card">
          <h2 className="card-title">
            <span>Live Shelf Stock Table (Click a row to inspect depletion chart)</span>
            <span className="badge badge-muted">{filteredStock.length} shelves shown</span>
          </h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Shelf / Sensor</th>
                  <th>Product</th>
                  <th>Weight (g)</th>
                  <th>Est. Units</th>
                  <th>Depletion Rate</th>
                  <th>Restocks Ignored</th>
                  <th>Projected Stock-Out</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {filteredStock.map((row) => (
                  <tr
                    key={row.sensor_id}
                    className={`clickable ${
                      selectedSensor?.sensor_id === row.sensor_id ? "selected-row" : ""
                    }`}
                    onClick={() => setSelectedSensorId(row.sensor_id)}
                  >
                    <td>
                      <strong>{row.shelf_code}</strong>
                      <div className="subtitle">
                        {row.sensor_id} ({row.qr_rfid_tag})
                      </div>
                    </td>
                    <td>
                      {row.product_name}{" "}
                      {row.category === "soft_fruit" && (
                        <span className="badge badge-soft">soft_fruit</span>
                      )}
                    </td>
                    <td>{row.latest_weight_g ?? "—"}</td>
                    <td>{row.estimated_units ?? "—"}</td>
                    <td>
                      {row.depletion_rate_g_per_hr !== null
                        ? `${row.depletion_rate_g_per_hr} g/hr (${row.depletion_rate_units_per_hr} u/hr)`
                        : "insufficient data"}
                    </td>
                    <td>{row.restock_intervals_ignored}</td>
                    <td>
                      {row.projected_stockout_at
                        ? `${formatTimestamp(row.projected_stockout_at)} (${row.hours_until_stockout}h)`
                        : "insufficient data"}
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          row.status === "ok" ? "badge-ok" : "badge-muted"
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <div className="two-col">
          <section className="card">
            <h2 className="card-title">Depletion Curve Chart</h2>
            <DepletionChart readings={readings} selectedSensor={selectedSensor} />
          </section>

          <section className="card">
            <h2 className="card-title">
              <span>Alerts (Manual Approval Only)</span>
              <span className="badge badge-muted">{alerts.length}</span>
            </h2>
            {alerts.length === 0 ? (
              <p className="subtitle">
                No alerts recorded yet. Run the simulator and click &ldquo;Evaluate Alerts&rdquo;.
              </p>
            ) : (
              <div className="alert-list">
                {alerts.map((alert) => {
                  const isSpoilage = alert.alert_type === "SPOILAGE_RISK";
                  const smsText = parseMockSms(alert.mock_channel_payload);
                  return (
                    <div
                      key={alert.id}
                      className={`alert-item ${isSpoilage ? "alert-spoilage" : "alert-reorder"}`}
                    >
                      <AlertIcon type={alert.alert_type} />
                      <div>
                        <div className="alert-title">
                          {alert.alert_type} — {alert.sensor_id}
                        </div>
                        <div className="alert-reason">{alert.reason}</div>
                        {smsText && <div className="alert-sms">Mock SMS: {smsText}</div>}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </div>

        <section className="card">
          <h2 className="card-title">
            <span>Weekly Wastage &amp; Store Aggregation Report (SIMULATED)</span>
            <span className="badge badge-soft">{report?.mode || "SIMULATED"}</span>
          </h2>
          {report ? (
            <>
              <p className="subtitle">
                Readings ingested: <strong>{report.total_readings}</strong> | Restock jumps
                filtered: <strong>{report.restock_events_detected}</strong> | Spoilage-risk
                products:{" "}
                <strong>
                  {report.flagged_spoilage_products.length > 0
                    ? report.flagged_spoilage_products.join(", ")
                    : "None"}
                </strong>
              </p>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Product (Store-Wide Total)</th>
                      <th>Category</th>
                      <th>Sensors</th>
                      <th>Total Weight (g)</th>
                      <th>Total Est. Units</th>
                      <th>Avg Depletion (g/hr)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.aggregated_products.map((prod) => (
                      <tr key={prod.product_id}>
                        <td>{prod.product_name}</td>
                        <td>{prod.category}</td>
                        <td>{prod.sensor_count}</td>
                        <td>{prod.total_weight_g}</td>
                        <td>{prod.total_estimated_units}</td>
                        <td>{prod.avg_depletion_rate_g_per_hr ?? "insufficient data"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="benchmark-note">{report.benchmark_note}</div>
            </>
          ) : (
            <p className="subtitle">Waiting for report data from backend...</p>
          )}
        </section>
            </>
          )}
        </>
        )}
      </div>
    </div>
  );
}
