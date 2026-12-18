"""Descarga de series OHLCV históricas para alimentar señales Turtle (solo lectura)."""

from __future__ import annotations

from typing import Final
import yfinance as yf

from src.turtle_risk import OHLCVBar

# Mapeo de tickers locales/CEDEARs hacia tickers de referencia en Yahoo Finance.
# Bonos locales (AO28, PR17) quedan en None para no romper la corrida si no hay serie OHLCV.
SYMBOL_TO_YAHOO: Final[dict[str, str | None]] = {
    "AAPL": "AAPL",
    "AMZN": "AMZN",
    "AO28": None,
    "BRKB": "BRK-B",
    "GLD": "GLD",
    "MSFT": "MSFT",
    "PR17": None,
    "QQQ": "QQQ",
    "SPY": "SPY",
    "V": "V",
}


def fetch_ohlcv_bars(
    symbol: str,
    period: str = "3mo",
    interval: str = "1d",
) -> list[OHLCVBar]:
    """Obtiene velas OHLCV históricas para un símbolo.

    Devuelve lista vacía si el activo no tiene mapeo OHLCV o si la descarga falla.
    """
    ticker = SYMBOL_TO_YAHOO.get(symbol.upper(), symbol.upper())
    if not ticker:
        return []

    try:
        df = yf.download(
            tickers=ticker,
            period=period,
            interval=interval,
            auto_adjust=False,
            progress=False,
            threads=False,
        )
    except Exception:
        return []

    if df is None or df.empty:
        return []

    # Si yfinance devuelve MultiIndex de columnas (por ejemplo ('Close', 'SPY')), aplana al ticker
    if hasattr(df.columns, "nlevels") and df.columns.nlevels > 1:
        if ticker in df.columns.get_level_values(-1):
            df = df.xs(ticker, axis=1, level=-1)
        else:
            df.columns = df.columns.get_level_values(0)

    bars: list[OHLCVBar] = []
    for _, row in df.iterrows():
        try:
            o = float(row["Open"])
            h = float(row["High"])
            l = float(row["Low"])
            c = float(row["Close"])
            v = float(row.get("Volume", 0.0) or 0.0)
        except (KeyError, TypeError, ValueError):
            continue

        if c > 0 and h >= l:
            bars.append(OHLCVBar(open=o, high=h, low=l, close=c, volume=v))

    return bars