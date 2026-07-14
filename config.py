import os
import sys
from telebot import apihelper

# Read the token strictly from the environment variable
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
if not TELEGRAM_BOT_TOKEN:
    print("Error: TELEGRAM_BOT_TOKEN environment variable is not set.", file=sys.stderr)
    print("Please set it in your environment or ensure ~/.bashrc is sourced.", file=sys.stderr)
    sys.exit(1)

# Configure long timeouts to handle large file operations (3000 seconds)
apihelper.CONNECT_TIMEOUT = 3000
apihelper.READ_TIMEOUT = 3000

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'data', 'bot.db')
DOWNLOAD_DIR = os.path.join(BASE_DIR, 'downloads')

# Ensure directories exist
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
