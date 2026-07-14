import os
import yt_dlp

class DownloadError(Exception):
    pass

class FileTooLargeError(DownloadError):
    pass

# Anti-bot options
YT_DL_COMMON_OPTS = {
    'extractor_args': {
        'youtube': {
            'player_client': ['android', 'web']
        }
    },
    'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-us,en;q=0.5',
    }
}

def extract_metadata(url):
    try:
        ydl_opts = {
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            **YT_DL_COMMON_OPTS
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return info
    except Exception as e:
        raise DownloadError(f"Failed to fetch video details: {str(e)}")

def download_video(url, output_dir, height=None, audio_option=None, metadata=None):
    try:
        if not metadata:
            metadata = extract_metadata(url)
            
        title = metadata.get('title', 'Video')
        duration = metadata.get('duration', 0)
        video_id = metadata.get('id', 'temp_video')
        
        # Build custom format query
        # Video resolution selector
        if height:
            video_part = f"bestvideo[height={height}][ext=mp4]/bestvideo[height={height}]"
        else:
            video_part = "bestvideo[ext=mp4]/bestvideo"
            
        # Audio track selector
        if not audio_option or audio_option == 'default':
            audio_part = "bestaudio[ext=m4a]/bestaudio"
        elif audio_option == 'all':
            # Grab format IDs of all unique languages
            audio_formats = [f for f in metadata.get('formats', []) if f.get('vcodec') == 'none' and f.get('acodec') != 'none']
            languages = {}
            for f in audio_formats:
                lang = f.get('language')
                if lang and lang != 'multiple':
                    if lang not in languages or f.get('tbr', 0) > languages[lang].get('tbr', 0):
                        languages[lang] = f
            if languages:
                audio_part = "+".join(f.get('format_id') for f in languages.values())
            else:
                audio_part = "bestaudio[ext=m4a]/bestaudio"
        else:
            # Specific language selected
            audio_formats = [f for f in metadata.get('formats', []) if f.get('vcodec') == 'none' and f.get('acodec') != 'none']
            matching_audios = [f for f in audio_formats if f.get('language') == audio_option]
            if matching_audios:
                best_audio = max(matching_audios, key=lambda x: x.get('tbr', 0) or x.get('filesize', 0) or 0)
                audio_part = best_audio.get('format_id')
            else:
                audio_part = f"bestaudio[language={audio_option}]/bestaudio"
                
        format_query = f"{video_part}+{audio_part}/best[height={height}]/best" if height else f"{video_part}+{audio_part}/best"
        
        ydl_opts = {
            'outtmpl': os.path.join(output_dir, f'{video_id}.%(ext)s'),
            'format': format_query,
            'merge_output_format': 'mp4',
            'noplaylist': True,
            'quiet': True,
            'no_warnings': True,
            **YT_DL_COMMON_OPTS
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            download_info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(download_info)
            
            # Verify file extension if merged
            if not os.path.exists(filename):
                base, ext = os.path.splitext(filename)
                mp4_filename = base + '.mp4'
                if os.path.exists(mp4_filename):
                    filename = mp4_filename
                else:
                    files = [os.path.join(output_dir, f) for f in os.listdir(output_dir) if f.startswith(video_id)]
                    if files:
                        filename = files[0]
                    else:
                        raise DownloadError("Downloaded file could not be found.")
                        
            actual_size = os.path.getsize(filename)
            if actual_size > 50 * 1024 * 1024:
                try:
                    os.remove(filename)
                except:
                    pass
                raise FileTooLargeError(f"Video file is too large ({actual_size / (1024*1024):.1f}MB). Telegram bots cannot upload files larger than 50MB.")
                
            return filename, title, actual_size, duration
            
    except DownloadError:
        raise
    except Exception as e:
        raise DownloadError(f"An unexpected error occurred: {str(e)}")
