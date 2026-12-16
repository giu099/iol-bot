# src/discord_notifier.py
import requests


def send_discord_embed(
    webhook_url: str,
    title: str,
    description: str,
    color: int = 0x2B2D31,
    fields: list[dict] | None = None,
    footer: str | None = None,
) -> None:
    """Envía un Embed estructurado a un canal de Discord vía Webhook."""
    chunks = _split_text(description, max_len=4000)

    for idx, chunk in enumerate(chunks):
        embed: dict = {
            "title": title if idx == 0 else f"{title} (cont.)",
            "description": chunk,
            "color": color,
        }
        if idx == len(chunks) - 1:
            if fields:
                embed["fields"] = fields[:25]  # Límite de Discord: 25 fields por embed
            if footer:
                embed["footer"] = {"text": footer}

        resp = requests.post(webhook_url, json={"embeds": [embed]}, timeout=15)
        resp.raise_for_status()


def _split_text(text: str, max_len: int = 4000) -> list[str]:
    """Divide textos largos respetando saltos de línea."""
    if len(text) <= max_len:
        return [text]

    chunks = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > max_len:
            chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)
    return chunks