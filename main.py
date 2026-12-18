import argparse
from pathlib import Path

from src.alerts import (
    evaluate_asset_alerts,
    load_portfolio_state,
    save_portfolio_state,
    sync_positions_with_state,
)
from src.config import Settings
from src.discord_notifier import send_discord_embed
from src.iol_client import IOLReadOnlyClient
from src.market_data import fetch_ohlcv_bars
from src.turtle_risk import calculate_n_from_ohlcv, compute_stop_price

STATE_FILE = Path("config/portfolio_state.json")


def run_init_check(settings: Settings) -> None:
    client = IOLReadOnlyClient(
        username=settings.iol_username,
        password=settings.iol_password,
    )
    portfolio = client.get_portfolio(country=settings.iol_country)
    assets = portfolio.get("activos", [])

    if not assets:
        summary = "No se encontraron activos en el portafolio o la estructura de respuesta vino vacía."
    else:
        lines = []
        for item in assets:
            titulo = item.get("titulo", {})
            simbolo = titulo.get("simbolo", "SIN_SIMBOLO")
            cantidad = item.get("cantidad", 0)
            ultimo_precio = item.get("ultimoPrecio", 0)
            valorizado = item.get("valorizado", 0)
            lines.append(
                f"- **{simbolo}**: {cantidad} unidades | Último: ${ultimo_precio} | Total: ${valorizado}"
            )
        summary = "\n".join(lines)

    print("=== POSICIONES DETECTADAS EN IOL ===")
    print(summary)

    if settings.webhook_logs:
        send_discord_embed(
            webhook_url=settings.webhook_logs,
            title="Configuración Inicial - Cartera IOL",
            description=summary,
            color=0x95A5A6,
            footer="Modo solo lectura | Sin ejecución de órdenes",
        )
        print("Resumen enviado a #config-y-logs.")
    else:
        print("DISCORD_WEBHOOK_LOGS vacío: se omitió el envío a Discord por ahora.")


def run_alerts_check(settings: Settings) -> None:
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

    alerts_found = 0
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
            cfg["n_value"] = round(n_val, 4)

            # Si aún no hay stop_price configurado, calcula una referencia inicial de 2N
            # sobre el último cierre OHLCV (útil para inspección; ajustalo si operás en ARS).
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

            # Solo pasar velas a evaluate_asset_alerts si la escala coincide con el precio actual
            # (evita falsos disparos por diferencia USD vs CEDEAR ARS en stop_price).
            last_close = bars[-1].close
            ratio = current_price / last_close if last_close > 0 else 0
            if 0.5 <= ratio <= 2.0:
                ohlcv_for_eval = bars

        triggered = evaluate_asset_alerts(
            symbol=symbol,
            current_price=current_price,
            asset_cfg=cfg,
            ohlcv_candles=ohlcv_for_eval,
        )

        for alert in triggered:
            alerts_found += 1
            desc = (
                f"**Activo:** {symbol}\n"
                f"**Precio actual:** ${alert['current_price']:.2f}\n"
                f"**Variación vs referencia:** {alert['pct_change']:+.2f}%\n"
                f"**Motivo:** {alert['reason']}"
            )
            print(f"[ALERTA] {alert['title']} -> {alert['reason']}")
            if settings.webhook_alerts:
                send_discord_embed(
                    webhook_url=settings.webhook_alerts,
                    title=alert["title"],
                    description=desc,
                    color=alert["color"],
                    footer="Solo informativo | Vos decidís si operar",
                )

    save_portfolio_state(STATE_FILE, state)
    print(f"Chequeo de alertas finalizado. Alertas nuevas enviadas: {alerts_found}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Monitor de Cartera IOL (Solo Lectura)")
    parser.add_argument(
        "--mode",
        choices=["init", "alerts"],
        default="init",
        help="Modo de ejecución del programa",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()

    if args.mode == "init":
        run_init_check(settings)
    elif args.mode == "alerts":
        run_alerts_check(settings)


if __name__ == "__main__":
    main()