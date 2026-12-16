"""Gestión de riesgo, pirámide y salidas estilo Turtle sobre series OHLCV.

Solo calcula métricas y señales informativas. No ejecuta órdenes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Mapping, Sequence

Direction = Literal["long", "short"]


@dataclass(frozen=True)
class OHLCVBar:
    """Vela individual en formato OHLCV."""

    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass
class UnitPosition:
    """Unidad abierta dentro de una posición."""

    entry_price: float
    contracts: int
    unit_index: int  # 1 a 4


@dataclass
class TradeState:
    """Estado actual de una operación bajo reglas Turtle."""

    symbol: str
    direction: Direction
    n_value: float
    stop_price: float
    max_units: int = 4
    units: list[UnitPosition] = field(default_factory=list)

    @property
    def total_contracts(self) -> int:
        return sum(u.contracts for u in self.units)

    @property
    def last_entry_price(self) -> float | None:
        return self.units[-1].entry_price if self.units else None


def _extract_ohlcv(
    candles: Sequence[OHLCVBar | Mapping[str, float]],
) -> tuple[list[float], list[float], list[float], list[float], list[float]]:
    """Extrae listas tipadas de Open, High, Low, Close y Volume desde OHLCV."""
    opens: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    volumes: list[float] = []

    for bar in candles:
        if isinstance(bar, OHLCVBar):
            o, h, l, c, v = bar.open, bar.high, bar.low, bar.close, bar.volume
        else:
            o = float(bar["open"])
            h = float(bar["high"])
            l = float(bar["low"])
            c = float(bar["close"])
            v = float(bar.get("volume", 0.0))

        opens.append(o)
        highs.append(h)
        lows.append(l)
        closes.append(c)
        volumes.append(v)

    return opens, highs, lows, closes, volumes


def calculate_n_from_ohlcv(
    candles: Sequence[OHLCVBar | Mapping[str, float]],
    period: int = 20,
) -> float:
    """1. Calcula 'N' (ATR suavizado de Wilder de 20 períodos) a partir de velas OHLCV."""
    if period <= 0:
        raise ValueError("El período de N debe ser mayor que 0.")

    _, highs, lows, closes, _ = _extract_ohlcv(candles)
    if len(closes) < period + 1:
        raise ValueError(
            f"Se necesitan al menos {period + 1} velas OHLCV para calcular N={period}."
        )

    tr_series: list[float] = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        tr_series.append(tr)

    n_current = sum(tr_series[:period]) / period
    for tr in tr_series[period:]:
        n_current = ((n_current * (period - 1)) + tr) / period

    return n_current


def calculate_position_size(
    total_capital: float,
    n_value: float,
    point_value: float = 1.0,
    risk_pct: float = 0.02,
    stop_n_multiplier: float = 2.0,
    allow_fractional: bool = False,
) -> float | int:
    """2. Tamaño de posición arriesgando como máximo `risk_pct` (2%) con stop a `2N`."""
    if total_capital <= 0:
        raise ValueError("El capital total debe ser mayor que 0.")
    if n_value <= 0 or point_value <= 0:
        raise ValueError("N y point_value deben ser mayores que 0.")
    if not (0 < risk_pct < 1):
        raise ValueError("risk_pct debe estar entre 0 y 1 (ej. 0.02).")
    if stop_n_multiplier <= 0:
        raise ValueError("stop_n_multiplier debe ser mayor que 0.")

    max_risk_amount = total_capital * risk_pct
    risk_per_unit = stop_n_multiplier * n_value * point_value
    raw_units = max_risk_amount / risk_per_unit

    return round(raw_units, 6) if allow_fractional else int(raw_units)


def compute_stop_price(
    reference_entry_price: float,
    n_value: float,
    direction: Direction,
    stop_n_multiplier: float = 2.0,
) -> float:
    """Calcula el precio de Stop Loss a `2N` desde el precio de entrada de referencia."""
    offset = stop_n_multiplier * n_value
    if direction == "long":
        return reference_entry_price - offset
    if direction == "short":
        return reference_entry_price + offset
    raise ValueError(f"Dirección no válida: {direction}")


def evaluate_pyramid_and_stop(
    trade: TradeState,
    latest_candle: OHLCVBar | Mapping[str, float],
    new_n_value: float | None = None,
    pyramid_step_n: float = 0.5,
    stop_n_multiplier: float = 2.0,
    apply_pyramid: bool = False,
    unit_contracts: int | None = None,
) -> dict:
    """3. Evalúa avance de +0.5N (máx. 4 unidades) y ajusta el Stop Loss a 2N de la nueva entrada."""
    if not trade.units:
        raise ValueError("No hay unidades abiertas en la posición.")

    _, _, _, closes, _ = _extract_ohlcv([latest_candle])
    current_price = closes[0]
    if current_price <= 0:
        raise ValueError("El precio de cierre/actual debe ser mayor que 0.")

    active_n = new_n_value if (new_n_value is not None and new_n_value > 0) else trade.n_value
    last_entry = trade.last_entry_price
    assert last_entry is not None

    if trade.direction == "long":
        favorable_move = current_price - last_entry
    elif trade.direction == "short":
        favorable_move = last_entry - current_price
    else:
        raise ValueError(f"Dirección no válida: {trade.direction}")

    move_in_n = favorable_move / active_n
    can_add_unit = (len(trade.units) < trade.max_units) and (
        favorable_move >= pyramid_step_n * active_n
    )

    ref_price = current_price if can_add_unit else last_entry
    candidate_stop = compute_stop_price(
        reference_entry_price=ref_price,
        n_value=active_n,
        direction=trade.direction,
        stop_n_multiplier=stop_n_multiplier,
    )

    if trade.direction == "long":
        updated_stop = max(trade.stop_price, candidate_stop)
    else:
        updated_stop = min(trade.stop_price, candidate_stop)

    previous_stop = trade.stop_price
    added_contracts = 0

    if can_add_unit and apply_pyramid:
        qty = (
            unit_contracts
            if unit_contracts is not None and unit_contracts > 0
            else trade.units[-1].contracts
        )
        trade.units.append(
            UnitPosition(
                entry_price=current_price,
                contracts=qty,
                unit_index=len(trade.units) + 1,
            )
        )
        trade.n_value = active_n
        trade.stop_price = updated_stop
        added_contracts = qty

    return {
        "symbol": trade.symbol,
        "direction": trade.direction,
        "current_price": current_price,
        "move_in_n": round(move_in_n, 4),
        "can_add_unit": can_add_unit,
        "units_count": len(trade.units),
        "max_units": trade.max_units,
        "added_contracts": added_contracts,
        "previous_stop": round(previous_stop, 4),
        "recommended_stop_all_units": round(updated_stop, 4),
    }


def evaluate_exit_signals_ohlcv(
    direction: Direction,
    candles: Sequence[OHLCVBar | Mapping[str, float]],
    stop_price: float,
    exit_lookback: int = 10,
) -> dict:
    """4. Salida dinámica (Take Profit por ruptura de 10 velas OHLCV o Stop Loss)."""
    if exit_lookback <= 0:
        raise ValueError("exit_lookback debe ser mayor que 0.")
    if len(candles) < exit_lookback:
        raise ValueError(
            f"Se requieren al menos {exit_lookback} velas OHLCV para evaluar la salida."
        )

    _, highs, lows, closes, _ = _extract_ohlcv(candles)
    current_price = closes[-1]

    lookback_slice_lows = (
        lows[-(exit_lookback + 1) : -1] if len(lows) > exit_lookback else lows[-exit_lookback:]
    )
    lookback_slice_highs = (
        highs[-(exit_lookback + 1) : -1]
        if len(highs) > exit_lookback
        else highs[-exit_lookback:]
    )

    min_10 = min(lookback_slice_lows)
    max_10 = max(lookback_slice_highs)

    stop_hit = False
    take_profit_hit = False
    reasons: list[str] = []

    if direction == "long":
        if current_price <= stop_price:
            stop_hit = True
            reasons.append(f"Stop Loss tocado ({current_price:.2f} <= {stop_price:.2f})")
        if current_price < min_10:
            take_profit_hit = True
            reasons.append(
                f"Ruptura del mínimo de {exit_lookback} períodos ({current_price:.2f} < {min_10:.2f})"
            )
    elif direction == "short":
        if current_price >= stop_price:
            stop_hit = True
            reasons.append(f"Stop Loss tocado ({current_price:.2f} >= {stop_price:.2f})")
        if current_price > max_10:
            take_profit_hit = True
            reasons.append(
                f"Ruptura del máximo de {exit_lookback} períodos ({current_price:.2f} > {max_10:.2f})"
            )
    else:
        raise ValueError(f"Dirección no válida: {direction}")

    signal = (
        "EXIT_STOP"
        if stop_hit
        else ("EXIT_TAKE_PROFIT_10P" if take_profit_hit else "HOLD_ALERT")
    )

    return {
        "signal": signal,
        "should_exit": stop_hit or take_profit_hit,
        "stop_hit": stop_hit,
        "take_profit_hit": take_profit_hit,
        "current_price": current_price,
        "stop_price": round(stop_price, 4),
        "channel_10p_low": round(min_10, 4),
        "channel_10p_high": round(max_10, 4),
        "reasons": reasons,
    }