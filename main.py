# main.py
import argparse
from src.config import Settings
from src.discord_notifier import send_discord_embed
from src.iol_client import IOLReadOnlyClient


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Monitor de Cartera IOL (Solo Lectura)")
    parser.add_argument(
        "--mode",
        choices=["init", "alerts", "weekly", "monthly"],
        default="init",
        help="Modo de ejecución del programa",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = Settings.from_env()

    if args.mode == "init":
        run_init_check(settings)
    else:
        print(f"El modo '{args.mode}' todavía está en construcción.")


if __name__ == "__main__":
    main()