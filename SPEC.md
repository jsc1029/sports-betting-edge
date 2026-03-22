# Sports Betting Edge System — Build Spec

## Overview
A complete NBA sports betting analytics platform: data pipeline + prediction model + live dashboard. The goal is to identify edge (true probability vs market probability) on NBA games, primarily for Kalshi binary contracts.

## Architecture

```
projects/sports-betting/
├── dashboard/              # Next.js dashboard (port 8447)
│   ├── src/app/
│   │   ├── page.tsx        # Today's games with edge indicators
│   │   ├── game/[id]/      # Deep game analysis view
│   │   ├── history/        # Historical bet tracking & P/L
│   │   ├── models/         # Model performance & calibration
│   │   └── api/
│   │       ├── games/      # GET today's games + projections
│   │       ├── odds/       # GET current odds from Odds API
│   │       ├── predict/    # POST run prediction for a game
│   │       ├── bets/       # CRUD bet tracking
│   │       └── backtest/   # GET model backtest results
│   └── package.json
├── engine/                 # Python analytics engine
│   ├── data/
│   │   ├── nba_api.py      # Pull from stats.nba.com (nba_api package)
│   │   ├── odds_api.py     # Pull from the-odds-api.com
│   │   ├── injuries.py     # Scrape/pull injury reports
│   │   └── refs.py         # Referee assignment + tendencies
│   ├── models/
│   │   ├── efficiency.py   # Adjusted efficiency model
│   │   ├── injury_adj.py   # Player on/off impact calculator
│   │   ├── pace.py         # Pace & possession estimator
│   │   ├── predict.py      # Main prediction pipeline
│   │   └── kelly.py        # Kelly criterion bet sizing
│   ├── backtest/
│   │   ├── historical.py   # Backtest against historical lines
│   │   └── calibration.py  # Model calibration analysis
│   └── cli.py              # CLI: `python -m engine predict BOS MIN`
├── data/                   # Cached data (gitignored)
│   ├── teams/              # Team stats cache
│   ├── players/            # Player stats/on-off cache
│   ├── odds/               # Historical odds snapshots
│   └── results/            # Game results for backtesting
├── reports/                # Generated reports (like our BOS-MIN one)
├── docs/                   # Strategy docs
├── scripts/                # Utility scripts
│   ├── daily_pull.py       # Cron: pull today's data
│   └── setup.py            # First-time setup
└── .env                    # API keys
```

## Data Sources & APIs

### 1. NBA Stats (nba_api Python package — FREE, no key needed)
```bash
pip install nba_api
```
- `leaguedashteamstats` — Team offensive/defensive ratings, pace, advanced stats
- `leaguedashplayerstats` — Player averages
- `teamvsplayer` — On/off court splits (CRITICAL for injury adjustment)
- `leaguegamelog` — Game-by-game results
- `boxscoreadvancedv3` — Per-game advanced stats
- `scoreboard` — Today's games

### 2. The Odds API (FREE tier: 500 requests/month)
- Sign up: https://the-odds-api.com
- Get odds from 15+ bookmakers simultaneously
- Endpoints: `/sports/basketball_nba/odds`, `/sports/basketball_nba/scores`
- We need an API key — store in .env as `ODDS_API_KEY`

### 3. Basketball Reference (scrape fallback)
- Team ratings page for adjusted ORtg/DRtg
- Player page for advanced stats

### 4. NBA Official (referee assignments)
- Scrape https://official.nba.com/referee-assignments/ daily

## Prediction Model

### Core: Injury-Adjusted Efficiency Model

**Step 1: Base Team Ratings**
Pull adjusted ORtg and DRtg for both teams from nba_api.

**Step 2: Injury Adjustment (THE EDGE)**
For each injured player:
- Pull team's on/off court differentials (ORtg with player ON vs OFF, DRtg with player ON vs OFF)
- Calculate impact: `injury_adjustment = (team_rating_ON - team_rating_OFF) * minutes_fraction`
- Adjust team ratings accordingly

Example: Edwards ON court, MIN ORtg = 119. Edwards OFF court, MIN ORtg = 113. Edwards plays 36 min/48 = 75%. 
Adjustment = -(119-113) * 0.75 = -4.5 pts/100 poss from ORtg.

**Step 3: Pace Estimation**
```
expected_pace = (team1_pace + team2_pace) / 2
# Home team gets slight pace control bonus
if home_team_pace < away_team_pace:
    expected_pace -= 0.5  # Home team slows it down
```

**Step 4: Score Projection**
```
# For each team:
expected_efficiency = team_adj_ortg + opp_adj_drtg - league_avg
projected_score = expected_efficiency * (expected_pace / 100)
```

**Step 5: Win Probability**
Convert projected margin to win probability using a logistic function calibrated to NBA data:
```
# Historical NBA: ~4.3 points per standard deviation
win_prob = 1 / (1 + exp(-margin / 4.3))
# Add ~3 points for home court
```

**Step 6: Edge Calculation**
```
edge = model_win_prob - market_implied_prob
# Bet when edge > 3% (configurable threshold)
```

### Rest/Schedule Factors
- Back-to-back: -2.5 points
- 3-in-4 nights: -1.5 points  
- Travel (cross-timezone): -1.0 points
- Home court advantage: +3.0 points (already in most models)

### Referee Impact (Phase 2)
- Track each ref crew's historical O/U tendency
- Adjust total projection by ref factor

## Dashboard Design

### Page 1: Today's Games (Home)
For each game today:
- Teams, time, TV
- Current odds (spread, ML, total) from multiple books
- **Our Model**: projected score, win prob, edge %
- **Edge indicator**: Green (>3% edge), Yellow (1-3%), Red (no edge)
- Injury impact summary
- Quick bet recommendation

### Page 2: Game Deep Dive (/game/[id])
- Full injury report with on/off impact numbers
- Pace matchup visualization
- ATS/O-U trends
- Referee crew tendencies
- Historical H2H
- Model breakdown (show each component's contribution)
- Similar past game comps

### Page 3: Bet Tracker (/history)
- Log bets: game, market, line, price, size, result
- Running P/L chart
- ROI by bet type (ML, spread, total, props)
- CLV tracking (did line move in our direction after betting?)

### Page 4: Model Performance (/models)
- Calibration plot (predicted prob vs actual win rate)
- Brier score over time
- Edge size vs actual ROI
- Breakdown by bet type, home/away, spread range

## Tech Stack
- **Dashboard**: Next.js 15, TypeScript, Tailwind, Recharts for charts
- **Engine**: Python 3.11+, nba_api, requests, numpy, scipy
- **Data**: JSON files in data/ directory (no database needed initially)
- **API bridge**: Dashboard calls Python engine via subprocess or local HTTP

## API Key Needed
- **The Odds API**: Free tier, 500 req/month. Sign up at https://the-odds-api.com
- Key goes in `.env` as `ODDS_API_KEY`
- For now, build the system to work WITHOUT the odds API (use manual odds input) and gracefully use it when available

## Environment Setup
```bash
cd projects/sports-betting
python3 -m venv venv
source venv/bin/activate
pip install nba_api requests numpy scipy
cd dashboard && npx create-next-app@latest . --typescript --tailwind --app --eslint
```

## Priority Order
1. **Engine core** — prediction model that works from CLI (`python -m engine predict BOS MIN`)
2. **Data pipeline** — nba_api integration for team stats + on/off splits
3. **Dashboard** — Today's games view with model output
4. **Odds integration** — Live odds comparison
5. **Bet tracking** — P/L and CLV
6. **Backtest** — Historical validation
7. **Model calibration** — Tune and improve

## Design Notes
- **LIGHT THEME** — clean, premium, sexy. NOT dark mode.
- Think: Linear meets Bloomberg meets a luxury sports brand
- Crisp whites, subtle grays, bold accent colors for edge indicators
- Typography-forward: large confident numbers, clean hierarchy
- Clean, data-dense but not cluttered — whitespace is your friend
- Mobile-first responsive (Junsu checks on phone constantly)
- Port 8447 (avoid conflicts with other projects)
- Smooth animations, micro-interactions, glass morphism cards
- Color coding: emerald green (strong edge >3%), amber (moderate 1-3%), muted gray (no edge)

## Betting Platform
- Primary platform: **Robinhood** (sports betting)
- Also uses **Kalshi** for binary contracts
- Track bets by platform in the bet tracker
