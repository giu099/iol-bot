export default function KpiGrid({ kpis }) {
  const fmtMoney = (n) =>
    new Intl.NumberFormat("es-AR", { style: "currency", currency: "ARS", maximumFractionDigits: 0 }).format(n || 0);

  return (
    <section className="kpi-grid">
      <div className="card">
        <div className="kpi-label">Valorizado Total</div>
        <div className="kpi-value">{fmtMoney(kpis.totalValued)}</div>
      </div>
      <div className="card">
        <div className="kpi-label">Posiciones Activas</div>
        <div className="kpi-value">{kpis.positionsCount}</div>
      </div>
      <div className="card">
        <div className="kpi-label">Promedio vs Referencia</div>
        <div className={`kpi-value ${kpis.avgPctVsRef >= 0 ? "pos" : "neg"}`}>
          {kpis.avgPctVsRef >= 0 ? "+" : ""}{kpis.avgPctVsRef}%
        </div>
      </div>
      <div className="card">
        <div className="kpi-label">Alertas Activas</div>
        <div className="kpi-value">{kpis.activeAlertsCount}</div>
      </div>
    </section>
  );
}