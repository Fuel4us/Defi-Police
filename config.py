"""
Configuration for Aave Health Factor Telegram Bot

Loads settings from environment variables (.env file)
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# TELEGRAM CONFIGURATION
# =============================================================================

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "YOUR_CHAT_ID_HERE")


# =============================================================================
# WALLET CONFIGURATION
# =============================================================================

WALLET_ADDRESS = os.getenv("WALLET_ADDRESS", "0x0000000000000000000000000000000000000000")
DEFAULT_CHAIN = os.getenv("DEFAULT_CHAIN", "base")


# =============================================================================
# SCHEDULER CONFIGURATION
# =============================================================================

UPDATE_INTERVAL_HOURS = int(os.getenv("UPDATE_INTERVAL_HOURS", "1"))


# =============================================================================
# DASHBOARD CONFIGURATION
# =============================================================================

DASHBOARD_WIDTH = 800
DASHBOARD_HEIGHT = 480
