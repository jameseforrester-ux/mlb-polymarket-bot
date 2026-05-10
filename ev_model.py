import math
from polymarket_client import get_today_mlb_markets

def fake_prediction_prob(market):
    """
    TEMP: simple heuristic to simulate a model probability.
    Later, replace with real pybaseball/statcast-based model.
    """
    base = 0.52
    if market["market_type"] == "moneyline" and market["selection"] == "home":
        base += 0.03  # small home-field bump
    elif "total_runs" in market["market_type"]:
        base = 0.5

    # Slightly randomize using hash of id to avoid identical values
    h = hash(market["id"]) % 10
    adj = (h - 5) / 100.0  # -0.05 to +0.04
    p = base + adj
    return max(0.01, min(0.99, p))

def kelly_bet_size(edge, win_prob, bankroll, kelly_fraction):
    """
    edge: difference between model prob and market implied prob
    win_prob: model probability (0-1)
    bankroll: current bankroll amount
    kelly_fraction: fraction of full Kelly to use (e.g. 0.5 for half Kelly)
    """
    if win_prob <= 0 or win_prob >= 1:
        return 0.0, 0.0

    # Approximate Kelly fraction for even odds-like bets
    full_kelly = (win_prob * 2 - 1)  # rough approximation
    stake_fraction = max(0.0, full_kelly * kelly_fraction)
    stake = bankroll * stake_fraction
    return stake_fraction, stake

def compute_ev(config):
    """
    Returns a list of bets with EV and recommendation info.
    """
    bankroll = config.get("bankroll", 1000.0)
    min_edge = config.get("min_edge", 0.03)
    kelly_fraction = config.get("kelly_fraction", 0.5)

    markets = get_today_mlb_markets()
    bets = []

    for m in markets:
        model_prob = fake_prediction_prob(m)
        market_prob = m["implied_prob"]
        decimal_odds = m["decimal_odds"]

        ev = model_prob * decimal_odds - 1.0
        edge = model_prob - market_prob

        # crude confidence: based on magnitude of edge
        conf = min(0.99, max(0.0, abs(edge) * 5))

        if ev > 0 and edge >= min_edge:
            stake_fraction, stake = kelly_bet_size(edge, model_prob, bankroll, kelly_fraction)

            bet = {
                "id": m["id"],
                "home_team": m["home_team"],
                "away_team": m["away_team"],
                "market_type": m["market_type"],
                "selection": m.get("selection"),
                "line": m.get("line"),
                "decimal_odds": decimal_odds,
                "model_prob": model_prob,
                "market_prob": market_prob,
                "ev": ev,
                "edge": edge,
                "conf": conf,
                "stake_fraction": stake_fraction,
                "stake": stake
            }
            bets.append(bet)

    return bets
  
