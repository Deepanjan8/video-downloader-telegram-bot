from telebot import TeleBot
from telebot.types import Message

def register_common_handlers(bot: TeleBot, db):
    @bot.message_handler(commands=['start', 'help'])
    def send_welcome(message: Message):
        user = message.from_user
        db.register_user(user.id, user.username, user.first_name)
        
        welcome_text = (
            "🎥 *Welcome to the Video Downloader Bot!*\n\n"
            "Just send me a video link from platforms like YouTube, TikTok, Instagram, Twitter/X, etc., and I will download and send it to you!\n\n"
            "*Available Commands:*\n"
            "• `/start` or `/help` - Show this message\n"
            "• `/myhistory` - Show your recent downloads\n"
            "• `/stats` - Show bot usage statistics"
        )
        bot.reply_to(message, welcome_text, parse_mode='Markdown')

    @bot.message_handler(commands=['stats'])
    def send_stats(message: Message):
        stats = db.get_stats()
        stats_text = (
            "📊 *Bot Statistics:*\n\n"
            f"• *Total Users:* {stats['total_users']}\n"
            f"• *Total Downloads:* {stats['total_downloads']}"
        )
        bot.reply_to(message, stats_text, parse_mode='Markdown')

    @bot.message_handler(commands=['myhistory'])
    def send_history(message: Message):
        downloads = db.get_user_downloads(message.from_user.id, limit=5)
        if not downloads:
            bot.reply_to(message, "You haven't downloaded any videos yet.")
            return
            
        history_text = "📅 *Your Recent Downloads:*\n\n"
        for i, (title, timestamp) in enumerate(downloads, 1):
            try:
                date_part = timestamp.split('T')[0]
                time_part = timestamp.split('T')[1][:5]
                formatted_time = f"{date_part} {time_part}"
            except:
                formatted_time = timestamp
            history_text += f"{i}. *{title}*\n   _Downloaded on {formatted_time}_\n\n"
            
        bot.reply_to(message, history_text, parse_mode='Markdown')
