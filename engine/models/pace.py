"""Possession and tempo estimation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .efficiency import TeamEfficiency


@dataclass
class PaceComponent:
    description: str
    value: float


@dataclass
class PaceEstimate:
    pace: float
    components: List[PaceComponent] = field(default_factory=list)

    def add(self, description: str, value: float) -> None:
        self.pace += value
        self.components.append(PaceComponent(description, value))


def estimate_pace(home: TeamEfficiency, away: TeamEfficiency, *, rest_edge: float = 0.0) -> PaceEstimate:
    base = (home.pace + away.pace) / 2
    estimate = PaceEstimate(pace=base, components=[PaceComponent("Base pace avg", base)])

    if home.pace < away.pace:
        estimate.add("Home tempo drag", -0.5)
    elif home.pace > away.pace:
        estimate.add("Home tempo push", 0.5)

    if rest_edge:
        estimate.add("Rest differential", rest_edge * 0.1)

    # Keep the output realistic (typically 90-110 possessions).
    estimate.pace = max(85.0, min(estimate.pace, 110.0))
    return estimate


__all__ = ["PaceEstimate", "estimate_pace"]
