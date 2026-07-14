import os
import re
import json
import threading
from telebot import TeleBot
from telebot.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from downloader import extract_metadata, download_video, DownloadError, FileTooLargeError
from config import DOWNLOAD_DIR

# Regex pattern to match common URLs
URL_PATTERN = re.compile(
    r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\ stage),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
)

def get_estimated_size(formats, height):
    v_size = 0
    for f in formats:
        if f.get('vcodec') != 'none' and f.get('height') == height:
            v_size = max(v_size, f.get('filesize') or f.get('filesize_approx') or 0)
    a_size = 0
    for f in formats:
        if f.get('vcodec') == 'none' and f.get('acodec') != 'none':
            a_size = max(a_size, f.get('filesize') or f.get('filesize_approx') or 0)
    return v_size + a_size

def register_download_handlers(bot: TeleBot, db):
    @bot.message_handler(func=lambda message: message.text and URL_PATTERN.search(message.text))
    def handle_link(message: Message):
        user = message.from_user
        db.register_user(user.id, user.username, user.first_name)
        
        urls = URL_PATTERN.findall(message.text)
        if not urls:
            return
        url = urls[0]
        
        status_msg = bot.reply_to(message, "⏳ *Extracting video details...*", parse_mode='Markdown')
        
        # Extract metadata in a background thread to prevent blocking polling
        threading.Thread(
            target=async_extract_metadata,
            args=(bot, db, message, status_msg, url),
            daemon=True
        ).start()

    @bot.callback_query_handler(func=lambda call: call.data.startswith('res:'))
    def handle_resolution_selection(call: CallbackQuery):
        parts = call.data.split(':')
        session_id = int(parts[1])
        height = int(parts[2])
        
        db.update_session_height(session_id, height)
        session = db.get_session(session_id)
        if not session:
            bot.answer_callback_query(call.id, "Session not found.", show_alert=True)
            return
            
        metadata = json.loads(session['metadata_json'])
        
        # Check if there are multiple audio tracks (languages)
        audio_formats = [f for f in metadata.get('formats', []) if f.get('vcodec') == 'none' and f.get('acodec') != 'none']
        languages = sorted(list(set(f.get('language') for f in audio_formats if f.get('language') and f.get('language') != 'multiple')))
        
        if len(languages) > 1:
            # Show audio selection keyboard
            bot.answer_callback_query(call.id, f"Selected {height}p resolution.")
            
            # Create audio keyboard
            markup = InlineKeyboardMarkup()
            for lang in languages:
                markup.add(InlineKeyboardButton(text=f"🔊 {lang.upper()}", callback_data=f"aud:{session_id}:{lang}"))
            markup.add(InlineKeyboardButton(text="🔊 All Audios", callback_data=f"aud:{session_id}:all"))
            
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=(
                    f"🎥 *Title:* {session['title']}\n"
                    f"📺 *Resolution:* {height}p\n\n"
                    "🔊 This video contains multiple audio tracks. Please select an audio track:"
                ),
                parse_mode='Markdown',
                reply_markup=markup
            )
        else:
            # Single audio or no language tags, proceed to download directly
            bot.answer_callback_query(call.id, "Starting download...")
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="⏳ *Download started, please wait...*",
                parse_mode='Markdown'
            )
            
            # Start download/upload in thread
            threading.Thread(
                target=async_download_and_upload,
                args=(bot, db, call.message, session['url'], height, 'default', metadata, session_id),
                daemon=True
            ).start()

    @bot.callback_query_handler(func=lambda call: call.data.startswith('aud:'))
    def handle_audio_selection(call: CallbackQuery):
        parts = call.data.split(':')
        session_id = int(parts[1])
        audio_option = parts[2]
        
        db.update_session_audio(session_id, audio_option)
        session = db.get_session(session_id)
        if not session:
            bot.answer_callback_query(call.id, "Session not found.", show_alert=True)
            return
            
        bot.answer_callback_query(call.id, f"Audio option: {audio_option.upper()}")
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"⏳ *Download started with {session['selected_height']}p resolution & {audio_option.upper()} audio, please wait...*",
            parse_mode='Markdown'
        )
        
        metadata = json.loads(session['metadata_json'])
        # Start download/upload in thread
        threading.Thread(
            target=async_download_and_upload,
            args=(bot, db, call.message, session['url'], session['selected_height'], audio_option, metadata, session_id),
            daemon=True
        ).start()

def async_extract_metadata(bot: TeleBot, db, message: Message, status_msg: Message, url: str):
    try:
        metadata = extract_metadata(url)
        title = metadata.get('title', 'Video')
        duration = metadata.get('duration', 0)
        
        # Store in session db
        session_id = db.create_session(message.from_user.id, url, title, duration, json.dumps(metadata))
        
        # Get unique heights for formats containing video
        video_formats = [f for f in metadata.get('formats', []) if f.get('vcodec') != 'none']
        heights = sorted(list(set(f.get('height') for f in video_formats if f.get('height'))), reverse=True)
        
        # Filter heights to common standard resolutions
        standard_heights = [1080, 720, 480, 360, 240, 144]
        available_heights = [h for h in heights if h in standard_heights]
        
        # If no standard resolution matches, use top 4 heights
        if not available_heights:
            available_heights = heights[:4]
            
        if not available_heights:
            # Fallback if no height info is present at all
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(text="Download Best Quality", callback_data=f"res:{session_id}:0"))
        else:
            markup = InlineKeyboardMarkup()
            for h in available_heights:
                size_bytes = get_estimated_size(metadata.get('formats', []), h)
                size_str = f" (~{size_bytes / (1024*1024):.1f}MB)" if size_bytes > 0 else ""
                warn = "⚠️ " if size_bytes > 50 * 1024 * 1024 else ""
                markup.add(InlineKeyboardButton(text=f"{warn}{h}p{size_str}", callback_data=f"res:{session_id}:{h}"))
                
        # Format duration
        mins, secs = divmod(duration, 60)
        hours, mins = divmod(mins, 60)
        dur_str = f"{hours:02d}:{mins:02d}:{secs:02d}" if hours else f"{mins:02d}:{secs:02d}"
        
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=status_msg.message_id,
            text=(
                f"🎥 *Title:* {title}\n"
                f"⏱️ *Duration:* {dur_str}\n\n"
                "Please select your preferred video resolution:"
            ),
            parse_mode='Markdown',
            reply_markup=markup
        )
        
    except DownloadError as e:
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=status_msg.message_id,
            text=f"❌ *Extraction failed!*\n\n{str(e)}",
            parse_mode='Markdown'
        )
    except Exception as e:
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=status_msg.message_id,
            text=f"❌ *An unexpected error occurred during extraction:*\n`{str(e)}`",
            parse_mode='Markdown'
        )

def async_download_and_upload(bot: TeleBot, db, message: Message, url: str, height: int, audio_option: str, metadata: dict, session_id: int):
    # Set height to None if it's 0 (our "Download Best Quality" fallback)
    h = None if height == 0 else height
    
    try:
        filename, title, file_size, duration = download_video(url, DOWNLOAD_DIR, height=h, audio_option=audio_option, metadata=metadata)
        
        # Update progress message
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.message_id,
            text="📤 *Downloading complete! Sending video to Telegram...*",
            parse_mode='Markdown'
        )
        
        # Send video
        with open(filename, 'rb') as video_file:
            bot.send_video(
                chat_id=message.chat.id,
                video=video_file,
                caption=f"🎥 *{title}*\n\nResolution: {height}p | Audio: {audio_option.upper()}\n\nDownloaded via @{bot.get_me().username}",
                duration=duration,
                parse_mode='Markdown',
                timeout=3000
            )
            
        # Log download record
        db.log_download(db.get_session(session_id)['user_id'], url, title, file_size)
        
        # Cleanup
        try:
            os.remove(filename)
        except:
            pass
            
        try:
            bot.delete_message(message.chat.id, message.message_id)
        except:
            pass
            
    except FileTooLargeError as e:
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.message_id,
            text=f"❌ *File too large!*\n\n{str(e)}",
            parse_mode='Markdown'
        )
    except DownloadError as e:
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.message_id,
            text=f"❌ *Download failed!*\n\n{str(e)}",
            parse_mode='Markdown'
        )
    except Exception as e:
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.message_id,
            text=f"❌ *An unexpected error occurred:*\n`{str(e)}`",
            parse_mode='Markdown'
        )
        if 'filename' in locals() and os.path.exists(filename):
            try:
                os.remove(filename)
            except:
                pass
