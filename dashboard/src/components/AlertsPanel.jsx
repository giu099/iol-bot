export default function AlertsPanel({ alerts }) {
  if (!alerts?.length) {
    return (
      <section className="card">
        <h3 style={{ marginTop: 0 }}>Alertas Activas</h3>
        <p style={{ color: "var(--muted)" }}>
          No hay alertas disparadas en la última corrida.
        </p>
      </section>
    );
  }

  return (
    <section className="card">
      <h3 style={{ marginTop: 0 }}>Alertas Activas ({alerts.length})</h3>
      {alerts.map((a, idx) => (
        <div className="alert-item" key={`${a.symbol}-${idx}`}>
          <strong>{a.title}</strong> — <span className="badge">{a.kind}</span>
          <p style={{ margin: "6px 0 0", color: "var(--muted)" }}>{a.reason}</p>
        </div>
      ))}
    </section>
  );
}