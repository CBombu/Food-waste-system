import React, { useCallback, useEffect, useMemo, useState } from "react";

const MONTHS = [
  { num: 1, label: "January (Maha)" },
  { num: 2, label: "February (Maha)" },
  { num: 3, label: "March (Maha/Yala)" },
  { num: 4, label: "April (Inter-monsoon)" },
  { num: 5, label: "May (Yala)" },
  { num: 6, label: "June (Yala)" },
  { num: 7, label: "July (Yala)" },
  { num: 8, label: "August (Yala)" },
  { num: 9, label: "September (Maha)" },
  { num: 10, label: "October (Maha)" },
  { num: 11, label: "November (Maha)" },
  { num: 12, label: "December (Maha)" },
];

export function CropAdvisoryView({ apiBase }) {
  const [farmers, setFarmers] = useState([]);
  const [districtFilter, setDistrictFilter] = useState("ALL");
  const [selectedFarmerId, setSelectedFarmerId] = useState("");
  const [targetMonth, setTargetMonth] = useState(3);
  const [market, setMarket] = useState("Dambulla");
  const [advisory, setAdvisory] = useState(null);
  const [viableList, setViableList] = useState([]);
  const [demandSignals, setDemandSignals] = useState([]);
  const [outcomes, setOutcomes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const [plantedCrop, setPlantedCrop] = useState("");
  const [plantedDate, setPlantedDate] = useState(new Date().toISOString().slice(0, 10));
  const [actualYieldKg, setActualYieldKg] = useState("");
  const [notes, setNotes] = useState("");

  useEffect(() => {
    fetch(`${apiBase}/advisory/farmers`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => {
        setFarmers(data);
        if (data.length > 0) {
          setSelectedFarmerId(String(data[0].id));
        }
      })
      .catch(() => setErrorMsg("Could not load SIMULATED farmer profiles."));
  }, [apiBase]);

  const districts = useMemo(() => [...new Set(farmers.map((f) => f.district))], [farmers]);

  const visibleFarmers = useMemo(() => {
    if (districtFilter === "ALL") return farmers;
    return farmers.filter((f) => f.district === districtFilter);
  }, [farmers, districtFilter]);

  useEffect(() => {
    if (visibleFarmers.length === 0) return;
    const stillVisible = visibleFarmers.some((f) => String(f.id) === String(selectedFarmerId));
    if (!stillVisible) {
      setSelectedFarmerId(String(visibleFarmers[0].id));
    }
  }, [visibleFarmers, selectedFarmerId]);

  const activeFarmer = useMemo(
    () => visibleFarmers.find((f) => String(f.id) === String(selectedFarmerId)) || visibleFarmers[0],
    [visibleFarmers, selectedFarmerId]
  );

  const loadAdvisoryAndOutcomes = useCallback(async () => {
    if (!activeFarmer) return;
    setLoading(true);
    setErrorMsg("");
    try {
      const [recRes, viableRes, outRes, sigRes] = await Promise.all([
        fetch(
          `${apiBase}/advisory/farmers/${activeFarmer.id}/recommendations?month=${targetMonth}&market=${encodeURIComponent(market)}&limit=3`
        ),
        fetch(
          `${apiBase}/advisory/viable-crops?district=${encodeURIComponent(activeFarmer.district)}&month=${targetMonth}&market=${encodeURIComponent(market)}`
        ),
        fetch(`${apiBase}/advisory/outcomes?farmer_id=${activeFarmer.id}`),
        fetch(`${apiBase}/advisory/demand-signal`),
      ]);
      if (!recRes.ok || !viableRes.ok || !outRes.ok || !sigRes.ok) {
        throw new Error("Failed to load crop advisory data from backend.");
      }
      const [recData, viableData, outData, sigData] = await Promise.all([
        recRes.json(),
        viableRes.json(),
        outRes.json(),
        sigRes.json(),
      ]);
      setAdvisory(recData);
      setViableList(viableData);
      setOutcomes(outData);
      setDemandSignals(sigData);
      if (recData.recommendations?.length > 0) {
        setPlantedCrop((prev) => prev || recData.recommendations[0].crop_name);
      }
    } catch (err) {
      setErrorMsg(err.message || "Error loading crop advisory.");
    } finally {
      setLoading(false);
    }
  }, [apiBase, activeFarmer, targetMonth, market]);

  useEffect(() => {
    loadAdvisoryAndOutcomes();
  }, [loadAdvisoryAndOutcomes]);

  const handleLogOutcome = async (e) => {
    e.preventDefault();
    if (!activeFarmer || !plantedCrop.trim()) return;
    setStatusMsg("");
    setErrorMsg("");
    try {
      const payload = {
        farmer_id: activeFarmer.id,
        planted_crop: plantedCrop.trim(),
        planted_date: plantedDate,
        actual_yield_kg: actualYieldKg === "" ? null : Number(actualYieldKg),
        notes: notes.trim() || null,
        is_simulated: 1,
      };
      const res = await fetch(`${apiBase}/advisory/outcomes`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error("Could not save planting outcome.");
      setActualYieldKg("");
      setNotes("");
      setStatusMsg("Logged planting outcome (SIMULATED).");
      await loadAdvisoryAndOutcomes();
    } catch (err) {
      setErrorMsg(err.message || "Failed to log planting outcome.");
    }
  };

  const monthLabel = MONTHS.find((m) => m.num === targetMonth)?.label || `Month ${targetMonth}`;

  return (
    <div>
      <section className="card no-print">
        <h2 className="card-title">
          <span>Farmer &amp; District Filter (SIMULATED Profiles + Real CBSL/DOA Data)</span>
          <button className="btn-primary" type="button" onClick={() => window.print()}>
            Print Cooperative Bulletin
          </button>
        </h2>
        <div className="drilldown-bar">
          <div className="filter-group">
            <label htmlFor="district-filter">District</label>
            <select
              id="district-filter"
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
            >
              <option value="ALL">All Districts</option>
              {districts.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div className="filter-group">
            <label htmlFor="farmer-select">Farmer Profile (SIMULATED)</label>
            <select
              id="farmer-select"
              value={activeFarmer ? String(activeFarmer.id) : ""}
              onChange={(e) => setSelectedFarmerId(e.target.value)}
            >
              {visibleFarmers.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name} ({f.district})
                </option>
              ))}
            </select>
          </div>
          <div className="filter-group">
            <label htmlFor="month-select">Planting Month</label>
            <select
              id="month-select"
              value={targetMonth}
              onChange={(e) => setTargetMonth(Number(e.target.value))}
            >
              {MONTHS.map((m) => (
                <option key={m.num} value={m.num}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>
          <div className="filter-group">
            <label htmlFor="market-select">Reference Wholesale Market</label>
            <select id="market-select" value={market} onChange={(e) => setMarket(e.target.value)}>
              <option value="Dambulla">Dambulla</option>
              <option value="Pettah">Pettah</option>
            </select>
          </div>
        </div>
        {activeFarmer && (
          <p className="subtitle" style={{ marginTop: "10px" }}>
            <strong>Land:</strong> {activeFarmer.land_extent_acres} acres |{" "}
            <strong>Irrigation:</strong> {activeFarmer.irrigation_type} |{" "}
            <strong>Past crops:</strong> {activeFarmer.past_crops}
          </p>
        )}
      </section>

      {errorMsg && <div className="error-box">{errorMsg}</div>}
      {statusMsg && <div className="success-box">{statusMsg}</div>}

      <section className="card printable-bulletin">
        <h2 className="card-title">
          <span>
            Cooperative Planting Bulletin — {activeFarmer?.district || "—"} ({monthLabel})
          </span>
          <span className="badge badge-soft">NON-MANDATORY ADVISORY</span>
        </h2>
        <p className="subtitle">
          Based on real CBSL/vegetablesSriLanka wholesale prices ({market}) and official DOA
          (doa.gov.lk) crop calendars. Farmer profile and SMS preview are marked{" "}
          <strong>SIMULATED</strong>.
        </p>

        {loading && <p className="subtitle">Loading recommendations...</p>}

        {!loading && advisory?.recommendations?.length === 0 && (
          <p className="subtitle">
            No crops met verified DOA planting rules for {activeFarmer?.district} in {monthLabel}.
          </p>
        )}

        {!loading && advisory?.recommendations?.length > 0 && (
          <div className="alert-list" style={{ marginTop: "10px" }}>
            {advisory.recommendations.map((rec) => (
              <div key={rec.rank} className="bulletin-card">
                <div className="bulletin-head">
                  <strong>
                    #{rec.rank} {rec.crop_name}
                  </strong>
                  <span>
                    Match: <strong>{rec.match_score}/100</strong> | Scarcity:{" "}
                    <strong>{rec.scarcity_score}/100</strong> | Duration:{" "}
                    <strong>{rec.growing_duration_days}</strong>
                  </span>
                </div>
                <div className="alert-reason">{rec.reason}</div>
                <div className="alert-sms">Mock SMS (HARTI 6666 style): {rec.mock_sms_text}</div>
                {rec.source_urls?.length > 0 && (
                  <div className="source-links">
                    DOA source:{" "}
                    {rec.source_urls.map((u, i) => (
                      <React.Fragment key={u}>
                        {i > 0 && " | "}
                        <a href={u} target="_blank" rel="noreferrer">
                          {u}
                        </a>
                      </React.Fragment>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card no-print">
        <h2 className="card-title">
          <span>Component A -&gt; B Retail Demand Signal (Anonymised, SIMULATED)</span>
          <span className="badge badge-sim">SIMULATED · Excluded from Historical Backtest</span>
        </h2>
        <p className="subtitle" style={{ marginBottom: "10px" }}>
          Store and shelf IDs are stripped before sharing. Product-level depletion boost only adjusts
          live recommendations and is kept strictly out of{" "}
          <code>docs/EVALUATION.md</code> backtests.
        </p>
        {demandSignals.length === 0 ? (
          <p className="subtitle">No active retail depletion signal recorded yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Produce Item</th>
                  <th>Anonymised Sensors</th>
                  <th>Avg Depletion (g/hr)</th>
                  <th>Ratio vs Expected</th>
                  <th>Live Boost</th>
                  <th>Tag</th>
                </tr>
              </thead>
              <tbody>
                {demandSignals.map((s) => (
                  <tr key={s.item}>
                    <td>
                      <strong>{s.item}</strong>
                    </td>
                    <td>{s.sensor_count}</td>
                    <td>{s.avg_depletion_rate_g_per_hr}</td>
                    <td>{s.demand_ratio}x</td>
                    <td>+{s.demand_boost_pts} pts</td>
                    <td>
                      <span className="badge badge-sim">{s.label}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="two-col no-print">
        <section className="card">
          <h2 className="card-title">Log Planting Outcome (Feedback Loop)</h2>
          <form onSubmit={handleLogOutcome} className="outcome-form">
            <div className="filter-group">
              <label htmlFor="planted-crop">Planted Crop</label>
              <input
                id="planted-crop"
                type="text"
                value={plantedCrop}
                onChange={(e) => setPlantedCrop(e.target.value)}
                placeholder="e.g. Beans"
                required
              />
            </div>
            <div className="filter-group">
              <label htmlFor="planted-date">Planted Date</label>
              <input
                id="planted-date"
                type="date"
                value={plantedDate}
                onChange={(e) => setPlantedDate(e.target.value)}
                required
              />
            </div>
            <div className="filter-group">
              <label htmlFor="actual-yield">Actual Yield (kg, optional)</label>
              <input
                id="actual-yield"
                type="number"
                min="0"
                step="0.1"
                value={actualYieldKg}
                onChange={(e) => setActualYieldKg(e.target.value)}
                placeholder="e.g. 420"
              />
            </div>
            <div className="filter-group">
              <label htmlFor="outcome-notes">Notes</label>
              <input
                id="outcome-notes"
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Optional farmer feedback"
              />
            </div>
            <button className="btn-primary" type="submit">
              Save Outcome (SIMULATED)
            </button>
          </form>

          <h3 style={{ fontSize: "0.95rem", marginTop: "16px" }}>Logged Outcomes</h3>
          {outcomes.length === 0 ? (
            <p className="subtitle">No outcomes logged for this farmer yet.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Crop</th>
                    <th>Yield (kg)</th>
                    <th>Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {outcomes.map((o) => (
                    <tr key={o.id}>
                      <td>{o.planted_date}</td>
                      <td>{o.planted_crop}</td>
                      <td>{o.actual_yield_kg ?? "—"}</td>
                      <td>{o.notes || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="card">
          <h2 className="card-title">
            <span>DOA Natural-Cycle Filter Results</span>
            <span className="badge badge-muted">{viableList.length} items</span>
          </h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Scarcity</th>
                  <th>Eligibility</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {viableList.map((c) => (
                  <tr key={c.item}>
                    <td>
                      <strong>{c.item}</strong>
                    </td>
                    <td>{c.scarcity_score}</td>
                    <td>
                      <span
                        className={`badge ${
                          c.eligibility === "VIABLE"
                            ? "badge-ok"
                            : c.eligibility === "UNKNOWN"
                              ? "badge-soft"
                              : "badge-muted"
                        }`}
                      >
                        {c.eligibility}
                      </span>
                    </td>
                    <td style={{ fontSize: "0.82rem" }}>{c.filter_reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
