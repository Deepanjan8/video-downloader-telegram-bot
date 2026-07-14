import os
import sys

# Ensure the root directory of the bot is in the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import telebot
from config import TELEGRAM_BOT_TOKEN, DB_PATH
from database import Database
from handlers.common import register_common_handlers
from handlers.download import register_download_handlers

def main():
    print("Initializing Database...")
    db = Database(DB_PATH)
    
    print("Initializing Bot...")
    bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)
    
    try:
        # Get and print bot details
        bot_info = bot.get_me()
        print(f"Bot started successfully: @{bot_info.username} (ID: {bot_info.id})")
    except Exception as e:
        print(f"Error: Failed to connect to Telegram API: {e}", file=sys.stderr)
        sys.exit(1)
    
    print("Registering Handlers...")
    register_common_handlers(bot, db)
    register_download_handlers(bot, db)
    
    print("Bot is listening for messages...")
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"Polling crashed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
