// dashboard/src/App.jsx
import { useEffect, useState } from "react";
import KpiGrid from "./components/KpiGrid";
import PositionsTable from "./components/PositionsTable";
import AlertsPanel from "./components/AlertsPanel";
import WeeklyReport from "./components/WeeklyReport";
import MonthlyOpportunities from "./components/MonthlyOpportunities";

const TABS = [
  { id: "stats", label: "Resumen & Stats" },
  { id: "alerts", label: "Alertas" },
  { id: "weekly", label: "Informe Semanal" },
  { id: "monthly", label: "Oportunidades Mensuales" },
];

export default function App() {
  const [data, setData] = useState(null);
  const [tab, setTab] = useState("stats");
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("/data/portfolio_dashboard.json", { cache: "no-store" })
      .then((res) => {
        if (!res.ok) throw new Error("No se pudo cargar portfolio_dashboard.json");
        return res.json();
      })
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="container"><div className="card neg">{error}</div></div>;
  if (!data) return <div className="container"><div className="card">Cargando estadísticas...</div></div>;

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1 style={{ margin: 0 }}>IOL Stats Monitor</h1>
          <div style={{ color: "var(--muted)", fontSize: 13 }}>
            Actualizado: {new Date(data.generatedAt).toLocaleString("es-AR")}
          </div>
        </div>
        <span className="badge">Solo lectura · Sin ejecución automática</span>
      </header>

      <KpiGrid kpis={data.kpis} />

      <nav className="tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`tab ${tab === t.id ? "active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {tab === "stats" && <PositionsTable positions={data.positions} />}
      {tab === "alerts" && <AlertsPanel alerts={data.alerts} />}
      {tab === "weekly" && <WeeklyReport report={data.weeklyReport} />}
      {tab === "monthly" && <MonthlyOpportunities items={data.monthlyOpportunities} />}
    </div>
  );
}