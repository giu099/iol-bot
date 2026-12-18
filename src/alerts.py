"""Evaluación de alertas informativas de precio y señales Turtle (sin ejecutar órdenes)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence

from src.turtle_risk import OHLCVBar, evaluate_exit_signals_ohlcv


def load_portfolio_state(state_path: Path) -> dict:
    if not state_path.exists():
        return {"monthly_budget": 0, "assets": {}}
    with state_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_portfolio_state(state_path: Path, state: dict) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with state_path.open("w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)


def sync_positions_with_state(state: dict, positions: list[dict]) -> dict[str, list[str]]:
    """Sincroniza activos y cantidades desde IOL hacia el estado local sin tocar umbrales."""
    assets_cfg: dict = state.setdefault("assets", {})
    added: list[str] = []
    updated_qty: list[str] = []

    for item in positions:
        titulo = item.get("titulo", {})
        symbol = titulo.get("simbolo")
        current_price = float(item.get("ultimoPrecio") or 0.0)
        qty = float(item.get("cantidad") or 0.0)

        if not symbol or current_price <= 0:
            continue

        if symbol not in assets_cfg:
            assets_cfg[symbol] = {
                "direction": "long",
                "quantity": qty,
                "reference_price": current_price,
                "last_synced_price": current_price,
                "threshold_up_pct": 8.0,
                "threshold_down_pct": 6.0,
                "n_value": None,
                "stop_price": None,
                "units_count": 1,
                "last_entry_price": None,
                "last_alert_key": None,
                "needs_threshold_review": True,
            }
            added.append(f"{symbol} ({qty})")
        else:
            prev_qty = float(assets_cfg[symbol].get("quantity") or 0.0)
            if qty != prev_qty:
                updated_qty.append(f"{symbol}: {prev_qty} -> {qty}")
            assets_cfg[symbol]["quantity"] = qty
            assets_cfg[symbol]["last_synced_price"] = current_price
            if assets_cfg[symbol].get("reference_price") is None:
                assets_cfg[symbol]["reference_price"] = current_price

    return {"added": added, "updated_qty": updated_qty}


def evaluate_asset_alerts(
    symbol: str,
    current_price: float,
    asset_cfg: dict,
    ohlcv_candles: Sequence[OHLCVBar | Mapping[str, float]] | None = None,
    exit_lookback: int = 10,
) -> list[dict]:
    """Devuelve una lista de alertas informativas disparadas para un activo."""
    if current_price <= 0:
        return []

    alerts: list[dict] = []
    ref_price = asset_cfg.get("reference_price")

    if ref_price is None or float(ref_price) <= 0:
        asset_cfg["reference_price"] = current_price
        return []

    ref = float(ref_price)
    pct_change = ((current_price - ref) / ref) * 100.0

    up_thresh = float(asset_cfg.get("threshold_up_pct", 8.0))
    down_thresh = abs(float(asset_cfg.get("threshold_down_pct", 6.0)))

    if pct_change >= up_thresh:
        alerts.append(
            {
                "kind": "UP_THRESHOLD",
                "color": 0x2ECC71,
                "title": f"Suba significativa: {symbol} (+{pct_change:.2f}%)",
                "reason": (
                    f"Subió +{pct_change:.2f}% frente a la referencia (${ref:.2f}) "
                    f"y superó el umbral de +{up_thresh:.2f}%. "
                    "Evaluar si corresponde tomar ganancias (decisión manual)."
                ),
                "current_price": current_price,
                "pct_change": pct_change,
            }
        )
    elif pct_change <= -down_thresh:
        alerts.append(
            {
                "kind": "DOWN_THRESHOLD",
                "color": 0xE74C3C,
                "title": f"Caída significativa: {symbol} ({pct_change:.2f}%)",
                "reason": (
                    f"Cayó {pct_change:.2f}% frente a la referencia (${ref:.2f}) "
                    f"y superó el umbral de caída de -{down_thresh:.2f}%. "
                    "Evaluar riesgo o posible oportunidad de compra (decisión manual)."
                ),
                "current_price": current_price,
                "pct_change": pct_change,
            }
        )

    stop_price = asset_cfg.get("stop_price")
    direction = asset_cfg.get("direction", "long")
    if ohlcv_candles and stop_price is not None and float(stop_price) > 0:
        exit_res = evaluate_exit_signals_ohlcv(
            direction=direction,
            candles=ohlcv_candles,
            stop_price=float(stop_price),
            exit_lookback=exit_lookback,
        )
        if exit_res["should_exit"]:
            is_stop = exit_res["stop_hit"]
            alerts.append(
                {
                    "kind": exit_res["signal"],
                    "color": 0xE74C3C if is_stop else 0xF39C12,
                    "title": f"Señal Turtle ({exit_res['signal']}): {symbol}",
                    "reason": " | ".join(exit_res["reasons"])
                    + " (Aviso informativo, sin ejecución automática).",
                    "current_price": current_price,
                    "pct_change": pct_change,
                }
            )

    triggered_now: list[dict] = []
    last_key = asset_cfg.get("last_alert_key")
    for item in alerts:
        alert_key = f"{item['kind']}:{round(item['pct_change'], 1)}"
        if alert_key != last_key:
            item["alert_key"] = alert_key
            triggered_now.append(item)

    if triggered_now:
        asset_cfg["last_alert_key"] = triggered_now[-1]["alert_key"]
    elif not alerts:
        asset_cfg["last_alert_key"] = None

    return triggered_now