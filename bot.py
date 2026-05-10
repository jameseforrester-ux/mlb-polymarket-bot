import os
import json
import logging
from datetime import time

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    CallbackQueryHandler,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz
from dotenv import load_dotenv

from ev_model import compute_ev
from summarizer import summarize

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

CONFIG_PATH = "config.json"

load_dotenv()

def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

def save_config(cfg):
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = load_config()
    chat_id = update.effective_chat.id
    cfg["chat_id"] = chat_id
    save_config(cfg)

    text = (
        "👋 Welcome to the MLB Edge Bot!\n\n"
        "Each morning at *08:00 Mountain Time* I'll scan Polymarket MLB markets,\n"
        "look for positive EV bets based on a simple model, and send you bet cards.\n\n"
        "Use these commands to configure:\n"
        "• /setbankroll <amount>\n"
        "• /setedge <min_edge_percent>\n"
        "• /setkelly <fraction 0-1>\n"
        "• /scan_now – run today's scan immediately\n"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def set_bankroll(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = load_config()
    try:
        amount = float(context.args[0])
        cfg["bankroll"] = amount
        save_config(cfg)
        await update.message.reply_text(f"✅ Bankroll set to ${amount:.2f}")
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /setbankroll 1000")

async def set_edge(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = load_config()
    try:
        pct = float(context.args[0]) / 100.0
        cfg["min_edge"] = pct
        save_config(cfg)
        await update.message.reply_text(f"✅ Minimum edge set to {pct:.2%}")
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /setedge 3  (for 3%)")

async def set_kelly(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = load_config()
    try:
        frac = float(context.args[0])
        if frac < 0 or frac > 1:
            raise ValueError
        cfg["kelly_fraction"] = frac
        save_config(cfg)
        await update.message.reply_text(f"✅ Kelly fraction set to {frac:.2f}")
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /setkelly 0.5")

async def scan_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = load_config()
    chat_id = cfg.get("chat_id") or update.effective_chat.id
    await send_daily_bets(context.bot, cfg, chat_id, manual=True)
    await update.message.reply_text("✅ Manual scan completed (check bet cards above).")

async def send_daily_bets(bot, cfg, chat_id, manual=False):
    bets = compute_ev(cfg)
    if not bets:
        msg = "No positive EV bets found today." if not manual else "No positive EV bets found in manual scan."
        await bot.send_message(chat_id=chat_id, text=msg)
        return

    for bet in bets:
        text = summarize(bet)
        keyboard = [
            [
                InlineKeyboardButton("View Raw Data", callback_data=f"detail_{bet['id']}"),
            ]
        ]
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown",
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("detail_"):
        bet_id = data.split("_", 1)[1]
        cfg = load_config()
        bets = compute_ev(cfg)
        bet = next((b for b in bets if b["id"] == bet_id), None)
        if not bet:
            await query.edit_message_text("Bet details not found (maybe expired).")
            return
        detail_text = (
            f"🔎 Raw details:\n\n"
            f"Game: {bet['home_team']} vs {bet['away_team']}\n"
            f"Market: {bet['market_type']}\n"
            f"Selection: {bet.get('selection')}\n"
            f"Line: {bet.get('line')}\n"
            f"Decimal odds: {bet['decimal_odds']}\n"
            f"Model prob: {bet['model_prob']:.3f}\n"
            f"Market prob: {bet['market_prob']:.3f}\n"
            f"EV: {bet['ev']:.3f}\n"
            f"Edge: {bet['edge']:.3f}\n"
            f"Stake: ${bet['stake']:.2f}\n"
        )
        await query.edit_message_text(detail_text)

def main():
    token = os.getenv("TELEGRAM_TOKEN")
    timezone = os.getenv("TIMEZONE", "America/Denver")

    if not token:
        raise RuntimeError("TELEGRAM_TOKEN not set in .env")

    application = ApplicationBuilder().token(token).build()

    # Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("setbankroll", set_bankroll))
    application.add_handler(CommandHandler("setedge", set_edge))
    application.add_handler(CommandHandler("setkelly", set_kelly))
    application.add_handler(CommandHandler("scan_now", scan_now))

    # Callback buttons
    application.add_handler(CallbackQueryHandler(button_handler))

    # Scheduler for 08:00 local time
    scheduler = AsyncIOScheduler(timezone=pytz.timezone(timezone))

    async def scheduled_job():
        cfg = load_config()
        chat_id = cfg.get("chat_id")
        if not chat_id:
            logger.info("No chat_id set yet; skipping scheduled job.")
            return
        await send_daily_bets(application.bot, cfg, chat_id)

    scheduler.add_job(scheduled_job, "cron", hour=8, minute=0)
    scheduler.start()

    application.run_polling()

if __name__ == "__main__":
    main()
