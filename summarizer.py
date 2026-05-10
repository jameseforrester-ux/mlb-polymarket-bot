def confidence_bar(conf):
    filled = int(conf * 10)
    empty = 10 - filled
    return "🟩" * filled + "⬜" * empty

def summarize(bet):
    team_text = f"{bet['home_team']} vs {bet['away_team']}"
    if bet["market_type"] == "moneyline":
        pick_side = "home" if bet["selection"] == "home" else "away"
        pick_team = bet["home_team"] if pick_side == "home" else bet["away_team"]
        base = f"⚾️ *Moneyline edge on {pick_team}* in {team_text}."
    elif "total_runs_over" in bet["market_type"]:
        base = f"⚾️ *Total runs OVER {bet['line']}* in {team_text}."
    else:
        base = f"⚾️ *Value bet* in {team_text}."

    ev_pct = bet["ev"] * 100
    edge_pct = bet["edge"] * 100
    conf_pct = bet["conf"] * 100
    kelly_pct = bet["stake_fraction"] * 100

    bar = confidence_bar(bet["conf"])

    details = (
        f"{base}\n\n"
        f"📊 Model vs Market:\n"
        f"• Model win prob: *{bet['model_prob']:.1%}*\n"
        f"• Market implied: *{bet['market_prob']:.1%}*\n"
        f"• Edge: *{edge_pct:.1f}%* | EV: *{ev_pct:.1f}%*\n\n"
        f"💰 Stake suggestion (Kelly):\n"
        f"• Kelly fraction: *{kelly_pct:.1f}%* of bankroll\n"
        f"• Recommended stake: *${bet['stake']:.2f}*\n\n"
        f"🎯 Confidence: *{conf_pct:.0f}%*\n"
        f"{bar}"
    )

    return details
