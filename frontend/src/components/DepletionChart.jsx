import React from "react";

function formatShortTime(isoStr) {
  const date = new Date(isoStr);
  if (Number.isNaN(date.getTime())) return isoStr;
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function DepletionChart({ readings, selectedSensor }) {
  if (!selectedSensor) {
    return <p className="subtitle">Select a shelf sensor to view its depletion curve.</p>;
  }

  const ordered = [...readings].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  );

  if (ordered.length < 2) {
    return (
      <p className="subtitle">
        Insufficient readings ({ordered.length}) for {selectedSensor.sensor_id} to draw a curve.
      </p>
    );
  }

  const width = 640;
  const height = 240;
  const padL = 56;
  const padR = 20;
  const padT = 18;
  const padB = 34;

  const times = ordered.map((r) => new Date(r.timestamp).getTime());
  const weights = ordered.map((r) => r.weight_g);
  const minT = Math.min(...times);
  const maxT = Math.max(...times);
  const minW = Math.max(0, Math.min(...weights) - 300);
  const maxW = Math.max(...weights) + 300;
  const spanT = maxT - minT || 1;
  const spanW = maxW - minW || 1;

  const xFor = (t) => padL + ((t - minT) / spanT) * (width - padL - padR);
  const yFor = (w) => height - padB - ((w - minW) / spanW) * (height - padT - padB);

  const segments = [];
  for (let i = 1; i < ordered.length; i += 1) {
    const prev = ordered[i - 1];
    const curr = ordered[i];
    const isRestock = curr.weight_g > prev.weight_g;
    segments.push({
      x1: xFor(times[i - 1]),
      y1: yFor(prev.weight_g),
      x2: xFor(times[i]),
      y2: yFor(curr.weight_g),
      isRestock,
    });
  }

  const yTicks = [0, 0.5, 1].map((frac) => Math.round(minW + frac * spanW));

  return (
    <div>
      <div className="chart-meta">
        <span>
          <strong>Sensor:</strong> {selectedSensor.sensor_id} ({selectedSensor.shelf_code})
        </span>
        <span>
          <strong>Product:</strong> {selectedSensor.product_name}
        </span>
        <span>
          <strong>Points:</strong> {ordered.length} (Blue = sales drop, Green dashed = restock jump)
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "auto" }} role="img">
        {yTicks.map((val) => {
          const y = yFor(val);
          return (
            <g key={val}>
              <line x1={padL} y1={y} x2={width - padR} y2={y} stroke="#e2ebe5" strokeWidth="1" />
              <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#53665c">
                {val}g
              </text>
            </g>
          );
        })}

        {segments.map((seg, idx) => (
          <line
            key={idx}
            x1={seg.x1}
            y1={seg.y1}
            x2={seg.x2}
            y2={seg.y2}
            stroke={seg.isRestock ? "#16a34a" : "#2563eb"}
            strokeWidth="2.5"
            strokeDasharray={seg.isRestock ? "5 3" : undefined}
          />
        ))}

        {ordered.map((r, idx) => (
          <circle
            key={r.id ?? idx}
            cx={xFor(times[idx])}
            cy={yFor(r.weight_g)}
            r="3"
            fill="#1e3a8a"
          >
            <title>{`${formatShortTime(r.timestamp)}: ${r.weight_g} g`}</title>
          </circle>
        ))}

        <text x={padL} y={height - 8} fontSize="11" fill="#53665c">
          {formatShortTime(ordered[0].timestamp)}
        </text>
        <text x={width - padR} y={height - 8} textAnchor="end" fontSize="11" fill="#53665c">
          {formatShortTime(ordered[ordered.length - 1].timestamp)}
        </text>
      </svg>
    </div>
  );
}
