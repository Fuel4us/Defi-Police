"""
Aave Health Factor Telegram Bot

Main entry point with Telegram bot and hourly scheduler.
"""

import asyncio
import logging
from datetime import datetime
from io import BytesIO

from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, ContextTypes
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config import (
    TELEGRAM_BOT_TOKEN, 
    TELEGRAM_CHAT_ID, 
    WALLET_ADDRESS, 
    DEFAULT_CHAIN,
    UPDATE_INTERVAL_HOURS
)
from aave_fetcher import fetch_aave_data, get_health_status
from dashboard import async_generate_dashboard as generate_dashboard

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Runtime state
current_wallet = WALLET_ADDRESS
current_chain = DEFAULT_CHAIN


async def send_dashboard(bot: Bot, chat_id: str):
    """Fetch data and send dashboard to chat."""
    logger.info(f"Generating dashboard for {current_wallet} on {current_chain}...")
    
    try:
        # Fetch Aave data
        data = fetch_aave_data(current_wallet, current_chain)
        
        if "error" in data:
            await bot.send_message(
                chat_id=chat_id,
                text=f"⚠️ Error fetching data: {data['error']}"
            )
            return
        
        # Generate dashboard image (returns file path)
        dashboard_path = await generate_dashboard(data, current_wallet)
        
        # Get status for caption
        hf = data.get("health_factor")
        status_text, _, emoji = get_health_status(hf)
        
        if hf is None:
            caption = f"{emoji} No Aave position found"
        elif hf == float('inf'):
            caption = f"{emoji} Health Factor: ∞ (No Debt)"
        else:
            caption = f"{emoji} Health Factor: {hf:.2f} ({status_text})"
        
        caption += f"\n🔗 Chain: {current_chain.upper()}"
        caption += f"\n⏰ {datetime.now().strftime('%H:%M:%S')}"
        
        # Send image from file
        with open(dashboard_path, 'rb') as photo_file:
            await bot.send_photo(
                chat_id=chat_id,
                photo=photo_file,
                caption=caption
            )
        logger.info("Dashboard sent successfully!")
        
    except Exception as e:
        logger.error(f"Error sending dashboard: {e}")
        import traceback
        traceback.print_exc()
        await bot.send_message(
            chat_id=chat_id,
            text=f"❌ Error generating dashboard: {str(e)}"
        )


async def scheduled_update(bot: Bot):
    """Scheduled task to send dashboard update."""
    logger.info("Running scheduled update...")
    await send_dashboard(bot, TELEGRAM_CHAT_ID)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    welcome_text = """
⚡ *AAVE Health Factor Monitor*

I'll send you beautiful dashboard updates every hour showing your Aave protocol health factor!

*Commands:*
• /health - Get dashboard now
• /setwallet <address> - Change wallet
• /setchain <chain> - Change chain (base, ethereum, polygon, arbitrum, optimism)
• /status - Current configuration

*Current Setup:*
"""
    welcome_text += f"• Wallet: `{current_wallet[:10]}...{current_wallet[-6:]}`\n"
    welcome_text += f"• Chain: {current_chain.upper()}\n"
    welcome_text += f"• Updates: Every {UPDATE_INTERVAL_HOURS} hour(s)"
    
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def health_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /health command - send dashboard immediately."""
    await update.message.reply_text("🔄 Generating dashboard...")
    await send_dashboard(context.bot, update.effective_chat.id)


async def setwallet_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /setwallet command."""
    global current_wallet
    
    if not context.args:
        await update.message.reply_text(
            "⚠️ Please provide a wallet address.\n"
            "Usage: `/setwallet 0x...`",
            parse_mode='Markdown'
        )
        return
    
    new_wallet = context.args[0]
    
    # Basic validation
    if not new_wallet.startswith('0x') or len(new_wallet) != 42:
        await update.message.reply_text("❌ Invalid wallet address. Must be 42 characters starting with 0x")
        return
    
    current_wallet = new_wallet
    await update.message.reply_text(
        f"✅ Wallet updated!\n`{new_wallet}`\n\nUse /health to get the dashboard.",
        parse_mode='Markdown'
    )


async def setchain_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /setchain command."""
    global current_chain
    
    valid_chains = ['base', 'ethereum', 'polygon', 'arbitrum', 'optimism', 'avalanche']
    
    if not context.args:
        await update.message.reply_text(
            f"⚠️ Please provide a chain.\n"
            f"Valid chains: {', '.join(valid_chains)}\n"
            f"Usage: `/setchain base`",
            parse_mode='Markdown'
        )
        return
    
    new_chain = context.args[0].lower()
    
    if new_chain not in valid_chains:
        await update.message.reply_text(f"❌ Invalid chain. Valid options: {', '.join(valid_chains)}")
        return
    
    current_chain = new_chain
    await update.message.reply_text(
        f"✅ Chain updated to *{new_chain.upper()}*\n\nUse /health to get the dashboard.",
        parse_mode='Markdown'
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command."""
    status_text = "📊 *Current Configuration*\n\n"
    status_text += f"• *Wallet:* `{current_wallet}`\n"
    status_text += f"• *Chain:* {current_chain.upper()}\n"
    status_text += f"• *Update Interval:* {UPDATE_INTERVAL_HOURS} hour(s)\n"
    status_text += f"• *Next Update:* On the hour, every hour"
    
    await update.message.reply_text(status_text, parse_mode='Markdown')


async def main():
    """Main entry point."""
    if TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("=" * 60)
        print("⚠️  SETUP REQUIRED")
        print("=" * 60)
        print("\n1. Open Telegram and message @BotFather")
        print("2. Send /newbot and follow the prompts")
        print("3. Copy the bot token and update config.py")
        print("4. Start a chat with your bot and send any message")
        print("5. Get your chat ID from:")
        print(f"   https://api.telegram.org/bot<TOKEN>/getUpdates")
        print("6. Update TELEGRAM_CHAT_ID in config.py")
        print("\nThen run this script again!")
        print("=" * 60)
        return
    
    print("🚀 Starting Aave Health Factor Bot...")
    print(f"📍 Monitoring: {current_wallet}")
    print(f"⛓️  Chain: {current_chain.upper()}")
    print(f"⏰ Updates every {UPDATE_INTERVAL_HOURS} hour(s)")
    
    # Create application
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Add command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("health", health_command))
    app.add_handler(CommandHandler("setwallet", setwallet_command))
    app.add_handler(CommandHandler("setchain", setchain_command))
    app.add_handler(CommandHandler("status", status_command))
    
    # Initialize scheduler
    scheduler = AsyncIOScheduler()
    
    # Schedule hourly updates
    scheduler.add_job(
        scheduled_update,
        trigger=IntervalTrigger(hours=UPDATE_INTERVAL_HOURS),
        args=[app.bot],
        id='hourly_dashboard',
        name='Send hourly dashboard update',
        replace_existing=True
    )
    
    # Start scheduler
    scheduler.start()
    print("✅ Scheduler started - sending updates every hour")
    
    # Initialize the app first
    await app.initialize()
    
    # Send initial dashboard
    if TELEGRAM_CHAT_ID != "YOUR_CHAT_ID_HERE":
        print("📤 Sending initial dashboard...")
        await send_dashboard(app.bot, TELEGRAM_CHAT_ID)
    
    # Run the bot
    print("🤖 Bot is running! Press Ctrl+C to stop.")
    await app.start()
    await app.updater.start_polling(allowed_updates=Update.ALL_TYPES)
    
    # Keep running until interrupted
    try:
        while True:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot stopped!")
