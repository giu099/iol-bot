export default function WeeklyReport({ report }) {
  return (
    <section className="grid-2">
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Top Subas vs Referencia</h3>
        {(report?.topGainers || []).map((item) => (
          <div key={item.symbol} style={{ display: "flex", justifyContent: "space-between", padding: "8px 0" }}>
            <span><strong>{item.symbol}</strong></span>
            <span className="pos">+{item.pctVsRef}%</span>
          </div>
        ))}
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Top Bajas / Cerca de Stop</h3>
        {(report?.topLosers || []).map((item) => (
          <div key={item.symbol} style={{ display: "flex", justifyContent: "space-between", padding: "8px 0" }}>
            <span><strong>{item.symbol}</strong></span>
            <span className="neg">{item.pctVsRef}%</span>
          </div>
        ))}
        {report?.nearStop?.length > 0 && (
          <p className="warn" style={{ marginBottom: 0 }}>
            Vigilar stop: {report.nearStop.map((x) => x.symbol).join(", ")}
          </p>
        )}
      </div>
    </section>
  );
}