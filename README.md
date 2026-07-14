# Video Downloader Telegram Bot

A fully functional, modular, and clean-architecture Telegram bot designed to download video and audio from various online platforms (YouTube, TikTok, Instagram, Twitter/X, etc.).

## Features

- **Quality Selection**: When a user sends a video link, the bot extracts the available resolutions (e.g. 1080p, 720p, 480p) and presents them as inline keyboard buttons along with estimated file sizes.
- **Multi-Audio Selection**: Detects if the video has multiple audio tracks/languages (such as multi-language YouTube uploads) and lets the user choose a specific track (e.g. English, Spanish) or merge all audios.
- **Asynchronous Execution**: Downloads and uploads are handled asynchronously on background threads to keep the main polling process fully active and stable.
- **SQLite Database Persistence**: Stores user sessions, tracks unique users, keeps a log of download operations, and supports checking user-specific download history (`/myhistory`) and global stats (`/stats`).
- **Robust Client Spoofing**: Implements the latest anti-bot player client arguments (`player_client=android,web`) and custom headers to completely bypass `HTTP Error 403: Forbidden` blocks.

## Architecture

The codebase follows a strict **Modular & Clean Architecture**:

- `config.py`: Configuration parameters, folder directories, and environment variable loaders.
- `database.py`: The SQLite database driver managing schema creation, registration, and sessions.
- `downloader.py`: Core downloader engine mapping format selections, calculating sizes, and running the `yt-dlp` download subprocess.
- `handlers/common.py`: Command handlers (`/start`, `/help`, `/stats`, `/myhistory`).
- `handlers/download.py`: Message regex listener for URLs, inline button selection, query callbacks, and thread-based downloader triggers.
- `main.py`: The main entry point to initialize components and start long polling.

## Prerequisites & Installation

Ensure you have `python3` and `ffmpeg` installed. On Debian/Kali Linux:

```bash
sudo apt-get update
sudo apt-get install -y ffmpeg yt-dlp
python3 -m pip install pyTelegramBotAPI
```

## Running the Bot

1. Export your bot token to your environment (or save it in your `~/.bashrc`):
   ```bash
   export TELEGRAM_BOT_TOKEN="your-telegram-bot-token"
   ```
2. Start the bot:
   ```bash
   python3 main.py
   ```
