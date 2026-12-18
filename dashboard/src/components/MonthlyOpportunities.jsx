export default function MonthlyOpportunities({ items }) {
  if (!items?.length) {
    return (
      <section className="card">
        <h3 style={{ marginTop: 0 }}>Oportunidades Mensuales</h3>
        <p style={{ color: "var(--muted)" }}>
          Sin retrocesos relevantes ni señales de asignación destacadas en este snapshot.
        </p>
      </section>
    );
  }

  return (
    <section className="grid-2">
      {items.map((op) => (
        <div className="card" key={op.symbol}>
          <div style={{ display: "flex", justifyContent: "space-between" }}>
            <strong>{op.symbol}</strong>
            <span className="badge">{op.category}</span>
          </div>
          <p style={{ color: "var(--muted)", margin: "8px 0" }}>{op.note}</p>
          <div>Precio: <strong>${op.price}</strong> · vs Ref: <strong>{op.pctVsRef}%</strong></div>
          {op.suggestedAllocation !== null && (
            <div>Asignación estimada: <strong>${op.suggestedAllocation}</strong></div>
          )}
        </div>
      ))}
    </section>
  );
}