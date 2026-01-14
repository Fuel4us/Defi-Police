# Aave Health Factor Telegram Bot

A sleek Telegram bot that generates visual dashboards showing Aave protocol health factors every hour.

## Setup

### 1. Get Your Telegram Bot Token

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` command
3. Choose a name for your bot (e.g., "My Aave Monitor")
4. Choose a username ending in `bot` (e.g., "my_aave_monitor_bot")
5. BotFather will give you a **token** like: `7123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw`
6. Copy this token!

### 2. Get Your Chat ID

1. Start a chat with your new bot (search for its username)
2. Send any message to it
3. Open this URL in your browser (replace TOKEN with your bot token):
   ```
   https://api.telegram.org/botTOKEN/getUpdates
   ```
4. Look for `"chat":{"id":123456789}` - that number is your Chat ID

### 3. Configure the Bot

Edit `config.py` and set:
- `TELEGRAM_BOT_TOKEN` - Your bot token from step 1
- `TELEGRAM_CHAT_ID` - Your chat ID from step 2

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Bot

```bash
python main.py
```

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/health` | Get health factor dashboard now |
| `/setwallet <address>` | Change wallet address |
| `/setchain <chain>` | Change chain (base, ethereum, polygon, arbitrum) |

## Features

- 🎨 Beautiful dark gradient dashboard with glassmorphism
- 📊 Color-coded health factor (🟢 Safe / 🟡 Caution / 🔴 Danger)
- ⏰ Automatic hourly updates
- 🔗 Multi-chain support
