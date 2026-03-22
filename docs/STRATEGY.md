# Sports Betting Strategy

## Edge Sources (Priority Ranked)

### 1. Injury-Adjusted Power Ratings
**Most exploitable edge.** When a key player is out, books adjust but markets lag — especially for same-game parlays and player props. 

Method: 
- Pull NBA Advanced Stats (team ORTG/DRTG with player on/off splits)
- Calculate adjustment: team rating without player X = base rating + (team_OFF - player_on_OFF) 
- Compare adjusted win probability to market price → edge

### 2. Pace & Matchup Modeling
- Expected possessions = f(team_pace, opponent_pace, ref_pace)
- Projected score = possessions × (OFF_rating / 100)
- Useful for totals and spreads

### 3. Rest/Schedule Factors
- Back-to-back penalty: ~2-3 points historically
- 3-in-4 nights: ~1.5 points
- Travel distance matters (cross-timezone)
- Home court: ~3 points (declining in modern NBA)

### 4. Referee Analysis
- Over/under tendencies per ref crew
- Foul rate impacts pace and FTA

### 5. Closing Line Value (CLV)
- Track opening vs closing lines
- If we consistently bet before line moves our direction, we have edge
- This is the gold standard metric for sharp betting

### 6. Player Prop Correlations
- Usage redistribution when star is out
- Correlated props: if Player A scores more, Player B likely gets fewer touches

## Data Sources

### Free / Scrapeable
- **NBA API (stats.nba.com)**: Advanced stats, player on/off, pace, box scores
- **Basketball Reference**: Historical, team/player stats
- **ESPN**: Injury reports, schedules
- **Odds API (the-odds-api.com)**: Real-time odds from multiple books (free tier: 500 requests/month)
- **NBA.com/stats**: Advanced metrics, play-by-play

### Paid (if we scale)
- Sportradar, Second Spectrum (player tracking)
- Historical odds databases

## Kalshi-Specific Notes
- Binary contracts: buy YES/NO at market price
- Edge = true probability - market price
- Liquidity varies — check spread before sizing
- NBA available: moneylines, spreads, totals, player props

## Process
1. Pull latest data (injuries, stats, odds)
2. Run models (injury-adjusted ratings, pace projections)
3. Compare model output to market odds
4. Identify edge plays
5. Size bets (Kelly criterion or fractional Kelly)
6. Track results for calibration
