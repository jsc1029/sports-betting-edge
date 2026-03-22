"""Command-line interface for the prediction engine."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from typing import List, Optional

from engine.data.nba_api import DataUnavailable
from engine.models.predict import predict_game


def _parse_date(value: str):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid date '{value}' (expected YYYY-MM-DD).") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sports betting edge engine")
    subparsers = parser.add_subparsers(dest="command")

    predict_parser = subparsers.add_parser("predict", help="Run the model for a matchup.")
    predict_parser.add_argument("home", help="Home team abbreviation, e.g. BOS.")
    predict_parser.add_argument("away", help="Away team abbreviation, e.g. MIN.")
    predict_parser.add_argument("--date", type=_parse_date, help="Game date (YYYY-MM-DD). Defaults to today.")
    predict_parser.add_argument("--decimal-odds", type=float, help="Market decimal odds for the home team.")
    predict_parser.add_argument("--american-odds", type=float, help="Market American odds for the home team.")
    predict_parser.add_argument("--json", action="store_true", help="Return raw JSON output.")
    return parser


def _format_prediction(result: dict) -> str:
    game = result["game"]
    projection = result["projection"]
    pace_info = result["pace"]
    market = projection.get("market", {})
    lines = [
        f"{game['away']['abbr']} @ {game['home']['abbr']} — {game['date']} (Season {game['season']})",
        f"Projected Score: {game['away']['abbr']} {projection['away_score']:.1f} / {game['home']['abbr']} {projection['home_score']:.1f}",
        f"Expected Margin: {projection['margin']:.2f} pts | Home win prob: {projection['home_win_probability']*100:.2f}%",
        f"Estimated Pace: {pace_info['estimated']:.1f} possessions",
    ]
    if projection.get("edge") is not None:
        lines.append(f"Edge vs Market: {projection['edge']*100:.2f}%")
    if projection.get("kelly_fraction") is not None:
        lines.append(f"Kelly Fraction: {projection['kelly_fraction']*100:.2f}% of bankroll")
    if market:
        odds_desc = []
        if market.get("american_odds") is not None:
            odds_desc.append(f"American {market['american_odds']:+}")
        if market.get("decimal_odds"):
            odds_desc.append(f"Decimal {market['decimal_odds']:.2f}")
        if odds_desc:
            lines.append("Market Odds: " + ", ".join(odds_desc))
        if market.get("warning"):
            lines.append(f"(Market warning: {market['warning']})")
    return "\n".join(lines)


def handle_predict(args: argparse.Namespace) -> int:
    try:
        result = predict_game(
            home_abbr=args.home,
            away_abbr=args.away,
            game_date=args.date,
            market_decimal_odds=args.decimal_odds,
            market_american_odds=args.american_odds,
        )
    except DataUnavailable as exc:
        sys.stderr.write(f"Data unavailable: {exc}\n")
        return 2
    except Exception as exc:  # pragma: no cover - CLI guard
        sys.stderr.write(f"Prediction failed: {exc}\n")
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(_format_prediction(result))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "predict":
        return handle_predict(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
