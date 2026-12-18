import argparse
from pathlib import Path

from src.alerts import (
    evaluate_asset_alerts,
    load_portfolio_state,
    save_portfolio_state,
    sync_positions_with_state,
)
from src.config import Settings
from src.dashboard_exporter import build_dashboard_payload, write_dashboard_json
from src.iol_client import IOLReadOnlyClient
from src.market_data import fetch_ohlcv_bars
from src.turtle_risk import calculate_n_from_ohlcv, compute_stop_price

STATE_FILE = Path("config/portfolio_state.json")


def run_sync_and_export(settings: Settings, evaluate_alerts: bool) -> None:
    client = IOLReadOnlyClient(
        username=settings.iol_username,
        password=settings.iol_password,
    )
    state = load_portfolio_state(STATE_FILE)
    assets_cfg: dict = state.setdefault("assets", {})

    portfolio = client.get_portfolio(country=settings.iol_country)
    positions = portfolio.get("activos", [])

    sync_summary = sync_positions_with_state(state, positions)
    if sync_summary["added"]:
        print("Activos nuevos detectados:", ", ".join(sync_summary["added"]))
    if sync_summary["updated_qty"]:
        print("Cantidades actualizadas:", ", ".join(sync_summary["updated_qty"]))

    n_by_symbol: dict[str, float | None] = {}
    collected_alerts: list[dict] = []

    for item in positions:
        titulo = item.get("titulo", {})
        symbol = titulo.get("simbolo")
        current_price = float(item.get("ultimoPrecio") or 0.0)
        if not symbol or current_price <= 0:
            continue

        cfg = assets_cfg.get(symbol)
        if not cfg:
            continue

        bars = fetch_ohlcv_bars(symbol=symbol, period="3mo", interval="1d")
        ohlcv_for_eval = None

        if len(bars) >= 21:
            n_val = calculate_n_from_ohlcv(bars, period=20)
            n_by_symbol[symbol] = round(n_val, 4)
            cfg["n_value"] = round(n_val, 4)

            if cfg.get("stop_price") is None:
                direction = cfg.get("direction", "long")
                ref_entry = float(cfg.get("reference_price") or bars[-1].close)
                cfg["stop_price"] = round(
                    compute_stop_price(
                        reference_entry_price=ref_entry,
                        n_value=n_val,
                        direction=direction,
                        stop_n_multiplier=2.0,
                    ),
                    4,
                )

            last_close = bars[-1].close
            ratio = current_price / last_close if last_close > 0 else 0
            if 0.5 <= ratio <= 2.0:
                ohlcv_for_eval = bars
        else:
            n_by_symbol[symbol] = cfg.get("n_value")

        if evaluate_alerts:
            triggered = evaluate_asset_alerts(
                symbol=symbol,
                current_price=current_price,
                asset_cfg=cfg,
                ohlcv_candles=ohlcv_for_eval,
            )
            for alert in triggered:
                collected_alerts.append(
                    {
                        "symbol": symbol,
                        "kind": alert["kind"],
                        "title": alert["title"],
                        "reason": alert["reason"],
                        "price": round(alert["current_price"], 2),
                        "pctChange": round(alert["pct_change"], 2),
                    }
                )

    save_portfolio_state(STATE_FILE, state)

    payload = build_dashboard_payload(
        state=state,
        positions=positions,
        active_alerts=collected_alerts,
        n_by_symbol=n_by_symbol,
    )
    write_dashboard_json(Path(settings.dashboard_output_path), payload)

    print(
        f"Exportación completada -> {settings.dashboard_output_path} "
        f"(posiciones: {len(payload['positions'])}, alertas: {len(collected_alerts)})."
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Monitor de Cartera IOL (Solo Lectura)")
    parser.add_argument(
        "--mode",
        choices=["init", "alerts"],
        default="alerts",
        help="Modo de ejecución",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()
    run_sync_and_export(settings=settings, evaluate_alerts=(args.mode == "alerts"))


if __name__ == "__main__":
    main()