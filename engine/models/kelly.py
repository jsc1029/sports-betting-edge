"""Bet sizing helpers."""
from __future__ import annotations

from typing import Optional


def american_to_decimal(odds: float) -> float:
    if odds > 0:
        return 1 + (odds / 100.0)
    else:
        return 1 + (100.0 / abs(odds))


def implied_prob_from_decimal(decimal_odds: float) -> float:
    if decimal_odds <= 1:
        raise ValueError("Decimal odds must be greater than 1.")
    return 1 / decimal_odds


def implied_prob_from_american(odds: float) -> float:
    if odds > 0:
        return 100.0 / (odds + 100.0)
    else:
        return float(abs(odds)) / (abs(odds) + 100.0)


def kelly_fraction(
    win_probability: float,
    *,
    american_odds: Optional[float] = None,
    decimal_odds: Optional[float] = None,
    fraction: float = 1.0,
) -> float:
    """
    Standard Kelly sizing.  `fraction` represents fractional Kelly (0.5 for
    half-Kelly, etc).
    """
    if decimal_odds is None and american_odds is None:
        raise ValueError("Provide either decimal_odds or american_odds.")
    if decimal_odds is None and american_odds is not None:
        decimal_odds = american_to_decimal(american_odds)
    assert decimal_odds is not None
    b = decimal_odds - 1
    q = 1 - win_probability
    edge = ((b * win_probability) - q) / b
    return max(0.0, edge * fraction)


__all__ = [
    "american_to_decimal",
    "implied_prob_from_decimal",
    "implied_prob_from_american",
    "kelly_fraction",
]
