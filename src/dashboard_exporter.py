"""Genera el payload JSON consumido por el dashboard React en Vercel."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path


def _classify_asset(symbol: str) -> str:
    upper = symbol.upper()
    if upper in {"AO28", "PR17"}:
        return "Bono"
    if upper in {"SPY", "QQQ", "GLD"}:
        return "ETF"
    return "CEDEAR"


def build_dashboard_payload(
    state: dict,
    positions: list[dict],
    active_alerts: list[dict],
    n_by_symbol: dict[str, float | None],
) -> dict:
    assets_cfg: dict = state.get("assets", {})
    monthly_budget = float(state.get("monthly_budget") or 0.0)

    rows: list[dict] = []
    total_value = 0.0

    for item in positions:
        titulo = item.get("titulo", {})
        symbol = titulo.get("simbolo")
        if not symbol:
            continue

        cfg = assets_cfg.get(symbol, {})
        qty = float(item.get("cantidad") or 0.0)
        price = float(item.get("ultimoPrecio") or 0.0)
        valued = float(item.get("valorizado") or (qty * price))
        total_value += valued

        ref_price = cfg.get("reference_price")
        ref_val = float(ref_price) if ref_price and float(ref_price) > 0 else None
        pct_vs_ref = ((price - ref_val) / ref_val * 100.0) if ref_val else 0.0

        stop_price = cfg.get("stop_price")
        stop_val = float(stop_price) if stop_price and float(stop_price) > 0 else None
        dist_stop_pct = (
            ((price - stop_val) / price * 100.0) if (stop_val and price > 0) else None
        )

        rows.append(
            {
                "symbol": symbol,
                "category": _classify_asset(symbol),
                "direction": cfg.get("direction", "long"),
                "quantity": qty,
                "price": round(price, 2),
                "valued": round(valued, 2),
                "referencePrice": round(ref_val, 2) if ref_val else None,
                "pctVsRef": round(pct_vs_ref, 2),
                "thresholdUpPct": float(cfg.get("threshold_up_pct", 8.0)),
                "thresholdDownPct": float(cfg.get("threshold_down_pct", 6.0)),
                "nValue": n_by_symbol.get(symbol, cfg.get("n_value")),
                "stopPrice": round(stop_val, 2) if stop_val else None,
                "distToStopPct": round(dist_stop_pct, 2) if dist_stop_pct is not None else None,
                "unitsCount": int(cfg.get("units_count", 1)),
            }
        )

    for r in rows:
        r["weightPct"] = round((r["valued"] / total_value * 100.0), 2) if total_value > 0 else 0.0

    rows.sort(key=lambda x: x["valued"], reverse=True)

    sorted_by_perf = sorted(rows, key=lambda x: x["pctVsRef"], reverse=True)
    top_gainers = sorted_by_perf[:3]
    top_losers = list(reversed(sorted_by_perf[-3:])) if rows else []

    near_stop = [
        r for r in rows if r["distToStopPct"] is not None and r["distToStopPct"] <= 10.0
    ]
    near_stop.sort(key=lambda x: x["distToStopPct"])

    opportunities = []
    for r in rows:
        if r["pctVsRef"] <= -3.0 or (r["distToStopPct"] is not None and r["distToStopPct"] >= 18.0):
            opportunities.append(
                {
                    "symbol": r["symbol"],
                    "category": r["category"],
                    "price": r["price"],
                    "pctVsRef": r["pctVsRef"],
                    "suggestedAllocation": round(monthly_budget / max(len(rows), 1), 2)
                    if monthly_budget > 0
                    else None,
                    "note": "Retroceso vs referencia" if r["pctVsRef"] <= -3.0 else "Margen cómodo vs stop 2N",
                }
            )

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "mode": "read-only",
        "kpis": {
            "totalValued": round(total_value, 2),
            "positionsCount": len(rows),
            "activeAlertsCount": len(active_alerts),
            "monthlyBudget": round(monthly_budget, 2),
            "avgPctVsRef": round(
                sum(r["pctVsRef"] for r in rows) / len(rows), 2
            )
            if rows
            else 0.0,
        },
        "positions": rows,
        "alerts": active_alerts,
        "weeklyReport": {
            "topGainers": top_gainers,
            "topLosers": top_losers,
            "nearStop": near_stop,
        },
        "monthlyOpportunities": opportunities,
    }


def write_dashboard_json(output_path: Path, payload: dict) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)