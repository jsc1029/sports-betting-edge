"""Adjusted efficiency helpers."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

LEAGUE_AVG_OFF_RTG = 114.0  # Updated annually; used for context only.
LEAGUE_AVG_DEF_RTG = 114.0


@dataclass
class AdjustmentBreakdown:
    injury_off: float = 0.0
    injury_def: float = 0.0
    rest: float = 0.0
    situational_off: float = 0.0
    situational_def: float = 0.0

    def off_total(self) -> float:
        return self.injury_off + self.rest + self.situational_off

    def def_total(self) -> float:
        return self.injury_def - self.rest + self.situational_def


@dataclass
class TeamEfficiency:
    team_id: int
    team_abbr: str
    base_off_rating: float
    base_def_rating: float
    pace: float
    adjustments: AdjustmentBreakdown = field(default_factory=AdjustmentBreakdown)

    @property
    def adjusted_off_rating(self) -> float:
        return self.base_off_rating + self.adjustments.off_total()

    @property
    def adjusted_def_rating(self) -> float:
        return self.base_def_rating + self.adjustments.def_total()


def from_team_row(team_row: Dict[str, float]) -> TeamEfficiency:
    return TeamEfficiency(
        team_id=int(team_row["TEAM_ID"]),
        team_abbr=team_row["TEAM_ABBREVIATION"],
        base_off_rating=float(team_row.get("OFF_RATING", team_row.get("OFFRTG", 0))),
        base_def_rating=float(team_row.get("DEF_RATING", team_row.get("DEFRTG", 0))),
        pace=float(team_row.get("PACE", 0)),
    )


def apply_injury_adjustment(team: TeamEfficiency, *, off_delta: float, def_delta: float) -> None:
    team.adjustments.injury_off += off_delta
    team.adjustments.injury_def += def_delta


def apply_rest_adjustment(team: TeamEfficiency, value: float) -> None:
    team.adjustments.rest += value


def apply_situational_adjustment(team: TeamEfficiency, *, offense: float = 0.0, defense: float = 0.0) -> None:
    team.adjustments.situational_off += offense
    team.adjustments.situational_def += defense


__all__ = [
    "TeamEfficiency",
    "AdjustmentBreakdown",
    "from_team_row",
    "apply_injury_adjustment",
    "apply_rest_adjustment",
    "apply_situational_adjustment",
    "LEAGUE_AVG_OFF_RTG",
    "LEAGUE_AVG_DEF_RTG",
]
