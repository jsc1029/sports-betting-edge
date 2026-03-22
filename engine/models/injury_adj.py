"""Player availability adjustments."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class PlayerImpact:
    player_name: str
    status: str
    off_delta: float
    def_delta: float
    minutes_fraction: float
    detail: Optional[str] = None


def _parse_minutes(raw) -> float:
    if raw is None:
        return 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str) and ":" in raw:
        minutes, seconds = raw.split(":")
        try:
            return float(minutes) + float(seconds) / 60
        except ValueError:
            return 0.0
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 0.0


def _minutes_fraction(row: Dict[str, Any]) -> float:
    # Clamp to realistic rotation range to avoid outsized adjustments.
    minutes = min(max(_parse_minutes(row.get("MIN")), 10.0), 40.0)
    return minutes / 48.0


def _impact_from_rows(
    player_name: str,
    status: str,
    on_row: Optional[Dict[str, Any]],
    off_row: Optional[Dict[str, Any]],
    *,
    severity: float,
    detail: Optional[str] = None,
) -> PlayerImpact:
    if not on_row or not off_row:
        # Without on/off data assume average starter impact of +/- 1 point.
        base_delta = 1.0 * severity
        return PlayerImpact(
            player_name=player_name,
            status=status,
            off_delta=-base_delta,
            def_delta=base_delta,
            minutes_fraction=0.75,
            detail=detail,
        )

    offense_gap = float(on_row.get("OFF_RATING", 0)) - float(off_row.get("OFF_RATING", 0))
    defense_gap = float(on_row.get("DEF_RATING", 0)) - float(off_row.get("DEF_RATING", 0))
    fraction = _minutes_fraction(on_row)
    off_delta = -(offense_gap * fraction * severity)
    def_delta = defense_gap * fraction * severity
    return PlayerImpact(
        player_name=player_name,
        status=status,
        off_delta=off_delta,
        def_delta=def_delta,
        minutes_fraction=fraction,
        detail=detail,
    )


def calculate_team_adjustment(
    team_abbr: str,
    injuries: List[Dict[str, Any]],
    on_off_payload: Dict[str, Any],
) -> Dict[str, Any]:
    """Aggregate on/off impacts for all listed injuries."""
    player_on = {row.get("PLAYER_ID"): row for row in on_off_payload.get("player_on_court", [])}
    player_off = {row.get("PLAYER_ID"): row for row in on_off_payload.get("player_off_court", [])}

    impacts: List[PlayerImpact] = []
    for entry in injuries:
        status = entry.get("status", "Out")
        if status.upper() not in {"OUT", "DOUBTFUL", "QUESTIONABLE"}:
            continue
        player_id = entry.get("player_id")
        player_name = entry.get("player_name") or "Unknown"
        severity = entry.get("status_severity", 1.0)
        impact = _impact_from_rows(
            player_name,
            status,
            player_on.get(player_id),
            player_off.get(player_id),
            severity=severity,
            detail=entry.get("details"),
        )
        impacts.append(impact)

    total_off = sum(i.off_delta for i in impacts)
    total_def = sum(i.def_delta for i in impacts)
    return {
        "team": team_abbr,
        "off_delta": total_off,
        "def_delta": total_def,
        "players": [i.__dict__ for i in impacts],
    }


__all__ = ["calculate_team_adjustment", "PlayerImpact"]
