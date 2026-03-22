"""Primary prediction pipeline."""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from datetime import date, datetime
from typing import Any, Dict, Optional

from engine.data import injuries as injury_data
from engine.data import nba_api, odds_api
from . import efficiency, injury_adj, pace, kelly

HOME_COURT_ADV = 3.0
LOGIT_STD_DEV = 4.3


@dataclass
class TeamContext:
    abbr: str
    info: Dict[str, Any]
    rating: efficiency.TeamEfficiency
    rest_adjustment: float
    injury_adjustment: Dict[str, Any]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "abbr": self.abbr,
            "team_id": self.info["id"],
            "city": self.info["city"],
            "name": self.info["full_name"],
            "rest_adjustment": self.rest_adjustment,
            "injury_adjustment": self.injury_adjustment,
            "rating": {
                "base_off": self.rating.base_off_rating,
                "base_def": self.rating.base_def_rating,
                "adj_off": self.rating.adjusted_off_rating,
                "adj_def": self.rating.adjusted_def_rating,
                "pace": self.rating.pace,
                "adjustments": asdict(self.rating.adjustments),
            },
        }


def _parse_game_date(raw: str) -> Optional[date]:
    for fmt in ("%b %d, %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _rest_adjustment(game_logs: Dict[str, Any], target_date: date) -> float:
    records = game_logs.get("records", [])
    penalties = 0.0
    parsed_dates = []
    for row in records:
        parsed = _parse_game_date(str(row.get("GAME_DATE", "")))
        if not parsed or parsed >= target_date:
            continue
        parsed_dates.append(parsed)
        if len(parsed_dates) >= 5:
            break
    if not parsed_dates:
        return 0.0

    parsed_dates.sort(reverse=True)
    last_game = parsed_dates[0]
    days_since = (target_date - last_game).days
    if days_since <= 1:
        penalties -= 2.5
    elif days_since == 2:
        penalties -= 1.0

    games_last4 = sum(1 for d in parsed_dates if (target_date - d).days <= 4)
    if games_last4 >= 3:
        penalties -= 1.5
    return penalties


def _build_team_context(
    abbr: str,
    *,
    season: str,
    target_date: date,
    team_stats_map: Dict[str, Dict[str, Any]],
    injury_groups: Dict[str, Any],
) -> TeamContext:
    team_info = nba_api.lookup_team_by_abbr(abbr)
    stats_row = team_stats_map.get(abbr.upper())
    if not stats_row:
        raise ValueError(f"No cached stats for team {abbr} in season {season}.")
    rating = efficiency.from_team_row(stats_row)

    logs = nba_api.fetch_team_game_logs(team_info["id"], season=season, last_n=10)
    rest_adj = _rest_adjustment(logs, target_date)
    if rest_adj:
        efficiency.apply_rest_adjustment(rating, rest_adj)

    on_off_payload = nba_api.fetch_team_on_off(team_info["id"], season=season)
    injury_group = injury_groups.get(abbr.upper(), [])
    injury_adjustment = injury_adj.calculate_team_adjustment(abbr, injury_group, on_off_payload)
    efficiency.apply_injury_adjustment(
        rating,
        off_delta=injury_adjustment["off_delta"],
        def_delta=injury_adjustment["def_delta"],
    )

    return TeamContext(
        abbr=abbr.upper(),
        info=team_info,
        rating=rating,
        rest_adjustment=rest_adj,
        injury_adjustment=injury_adjustment,
    )


def _expected_scores(
    home: TeamContext,
    away: TeamContext,
    pace_estimate: pace.PaceEstimate,
) -> Dict[str, float]:
    home_eff = home.rating.adjusted_off_rating + away.rating.adjusted_def_rating - efficiency.LEAGUE_AVG_OFF_RTG
    away_eff = away.rating.adjusted_off_rating + home.rating.adjusted_def_rating - efficiency.LEAGUE_AVG_DEF_RTG
    possessions_factor = pace_estimate.pace / 100.0
    return {
        "home": home_eff * possessions_factor,
        "away": away_eff * possessions_factor,
    }


def _market_snapshot(
    home_abbr: str,
    away_abbr: str,
    target_date: date,
    *,
    provided_decimal_odds: Optional[float],
    provided_american_odds: Optional[float],
) -> Dict[str, Any]:
    if provided_decimal_odds or provided_american_odds:
        decimal_odds = provided_decimal_odds
        if decimal_odds is None and provided_american_odds is not None:
            decimal_odds = kelly.american_to_decimal(provided_american_odds)
        market_prob = kelly.implied_prob_from_decimal(decimal_odds) if decimal_odds else None
        return {
            "source": "cli",
            "decimal_odds": decimal_odds,
            "american_odds": provided_american_odds,
            "implied_probability": market_prob,
        }
    try:
        odds_payload = odds_api.fetch_odds(game_date=target_date)
    except odds_api.OddsUnavailable as exc:
        return {
            "source": "the-odds-api",
            "warning": str(exc),
            "implied_probability": None,
        }

    selection = odds_api.find_best_moneyline(
        odds_payload,
        home_team=home_abbr,
        away_team=away_abbr,
    )
    if not selection:
        warning = odds_payload.get("meta", {}).get("warning")
        return {
            "source": "the-odds-api",
            "warning": warning or "No odds found for matchup.",
            "implied_probability": None,
        }
    american_odds = selection["home"]["price"] if selection.get("home") else None
    decimal_odds = kelly.american_to_decimal(american_odds) if american_odds else None
    implied = kelly.implied_prob_from_decimal(decimal_odds) if decimal_odds else None
    return {
        "source": selection["home"].get("bookmaker") if selection.get("home") else "unknown",
        "home_price_american": american_odds,
        "decimal_odds": decimal_odds,
        "implied_probability": implied,
        "raw": selection,
    }


def _win_probability(margin: float) -> float:
    return 1 / (1 + math.exp(-(margin + HOME_COURT_ADV) / LOGIT_STD_DEV))


def predict_game(
    *,
    home_abbr: str,
    away_abbr: str,
    game_date: Optional[date] = None,
    market_decimal_odds: Optional[float] = None,
    market_american_odds: Optional[float] = None,
) -> Dict[str, Any]:
    target_date = game_date or datetime.utcnow().date()
    season = nba_api.determine_season(target_date=target_date)
    team_stats = nba_api.fetch_team_stats(season)
    stats_map = {row["TEAM_ABBREVIATION"].upper(): row for row in team_stats["records"]}

    try:
        injury_report = injury_data.fetch_injury_report(target_date)
        injury_groups = injury_data.injuries_by_team(injury_report)
    except Exception as exc:  # pragma: no cover - network fallback
        injury_report = {
            "game_date": target_date.isoformat(),
            "reports": [],
            "warning": str(exc),
        }
        injury_groups = {}

    home_ctx = _build_team_context(
        home_abbr,
        season=season,
        target_date=target_date,
        team_stats_map=stats_map,
        injury_groups=injury_groups,
    )
    away_ctx = _build_team_context(
        away_abbr,
        season=season,
        target_date=target_date,
        team_stats_map=stats_map,
        injury_groups=injury_groups,
    )

    rest_edge = home_ctx.rest_adjustment - away_ctx.rest_adjustment
    pace_estimate = pace.estimate_pace(home_ctx.rating, away_ctx.rating, rest_edge=rest_edge)
    scores = _expected_scores(home_ctx, away_ctx, pace_estimate)
    margin = scores["home"] - scores["away"]
    win_prob = _win_probability(margin)

    market = _market_snapshot(
        home_ctx.abbr,
        away_ctx.abbr,
        target_date,
        provided_decimal_odds=market_decimal_odds,
        provided_american_odds=market_american_odds,
    )
    market_prob = market.get("implied_probability")
    edge = win_prob - market_prob if market_prob is not None else None
    kelly_fraction = None
    if market_prob is not None and market.get("decimal_odds"):
        kelly_fraction = kelly.kelly_fraction(
            win_prob,
            decimal_odds=market["decimal_odds"],
        )

    return {
        "game": {
            "date": target_date.isoformat(),
            "season": season,
            "home": home_ctx.as_dict(),
            "away": away_ctx.as_dict(),
        },
        "injuries": injury_report,
        "pace": {
            "estimated": pace_estimate.pace,
            "components": [component.__dict__ for component in pace_estimate.components],
        },
        "projection": {
            "home_score": scores["home"],
            "away_score": scores["away"],
            "margin": margin,
            "home_win_probability": win_prob,
            "edge": edge,
            "kelly_fraction": kelly_fraction,
            "market": market,
        },
    }


__all__ = ["predict_game"]
