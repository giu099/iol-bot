export default function PositionsTable({ positions }) {
  return (
    <section className="card">
      <h3 style={{ marginTop: 0 }}>Cartera y Riesgo Turtle</h3>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Activo</th>
              <th>Tipo</th>
              <th>Cant.</th>
              <th>Precio</th>
              <th>Valorizado</th>
              <th>Peso</th>
              <th>vs Ref</th>
              <th>N (ATR 20)</th>
              <th>Stop 2N</th>
              <th>Margen Stop</th>
            </tr>
          </thead>
          <tbody>
            {positions.map((p) => (
              <tr key={p.symbol}>
                <td><strong>{p.symbol}</strong></td>
                <td>{p.category}</td>
                <td>{p.quantity}</td>
                <td>${p.price}</td>
                <td>${p.valued}</td>
                <td>{p.weightPct}%</td>
                <td className={p.pctVsRef >= 0 ? "pos" : "neg"}>
                  {p.pctVsRef >= 0 ? "+" : ""}{p.pctVsRef}%
                </td>
                <td>{p.nValue ?? "—"}</td>
                <td>{p.stopPrice ? `$${p.stopPrice}` : "—"}</td>
                <td className={p.distToStopPct !== null && p.distToStopPct <= 10 ? "warn" : ""}>
                  {p.distToStopPct !== null ? `${p.distToStopPct}%` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}