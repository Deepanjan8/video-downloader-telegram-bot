import os
import sys
import asyncio
import threading
from aiohttp import web

# Ensure the root directory of the bot is in the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import telebot
from config import TELEGRAM_BOT_TOKEN, DB_PATH
from database import Database
from handlers.common import register_common_handlers
from handlers.download import register_download_handlers

async def handle_health_check(request):
    return web.Response(text="OK", status=200)

def start_health_server():
    # Set up a new asyncio event loop for this background thread
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    app = web.Application()
    app.router.add_get('/', handle_health_check)
    
    port = int(os.environ.get('PORT', 8000))
    runner = web.AppRunner(app)
    
    loop.run_until_complete(runner.setup())
    site = web.TCPSite(runner, '0.0.0.0', port)
    
    loop.run_until_complete(site.start())
    print(f"Health check web server running on port {port}...")
    loop.run_forever()

def main():
    print("Starting Health Check Web Server...")
    threading.Thread(target=start_health_server, daemon=True).start()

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
