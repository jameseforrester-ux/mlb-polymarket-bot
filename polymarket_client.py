import datetime as dt

def get_today_mlb_markets():
    """
    TEMP STUB:
    Returns a list of fake markets so we can test the bot end-to-end.
    Replace later with real Polymarket API calls.
    """
    today = dt.date.today().isoformat()
    return [
        {
            "id": "fake1",
            "game_date": today,
            "home_team": "New York Yankees",
            "away_team": "Boston Red Sox",
            "market_type": "moneyline",
            "selection": "home",
            "decimal_odds": 1.90,
            "implied_prob": 1 / 1.90
        },
        {
            "id": "fake2",
            "game_date": today,
            "home_team": "Los Angeles Dodgers",
            "away_team": "San Francisco Giants",
            "market_type": "total_runs_over",
            "line": 8.5,
            "selection": "over",
            "decimal_odds": 1.95,
            "implied_prob": 1 / 1.95
        }
    ]
