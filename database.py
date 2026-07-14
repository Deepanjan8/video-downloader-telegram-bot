import sqlite3
import os
from datetime import datetime

class Database:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()
        
    def _get_connection(self):
        return sqlite3.connect(self.db_path)
        
    def init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    date_joined TEXT
                )
            ''')
            # Downloads history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS downloads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    url TEXT,
                    title TEXT,
                    file_size INTEGER,
                    timestamp TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(user_id)
                )
            ''')
            # Download Sessions table for inline callback queries
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS download_sessions (
                    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    url TEXT,
                    title TEXT,
                    duration INTEGER,
                    selected_height INTEGER,
                    selected_audio TEXT,
                    metadata_json TEXT,
                    created_at TEXT
                )
            ''')
            conn.commit()

    def register_user(self, user_id, username, first_name):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
            if not cursor.fetchone():
                cursor.execute(
                    'INSERT INTO users (user_id, username, first_name, date_joined) VALUES (?, ?, ?, ?)',
                    (user_id, username, first_name, datetime.now().isoformat())
                )
                conn.commit()
                return True
        return False

    def log_download(self, user_id, url, title, file_size):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO downloads (user_id, url, title, file_size, timestamp) VALUES (?, ?, ?, ?, ?)',
                (user_id, url, title, file_size, datetime.now().isoformat())
            )
            conn.commit()

    def get_stats(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM users')
            total_users = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM downloads')
            total_downloads = cursor.fetchone()[0]
            
            return {
                'total_users': total_users,
                'total_downloads': total_downloads
            }

    def get_user_downloads(self, user_id, limit=5):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT title, timestamp FROM downloads WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?',
                (user_id, limit)
            )
            return cursor.fetchall()

    def create_session(self, user_id, url, title, duration, metadata_json):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO download_sessions (user_id, url, title, duration, selected_height, selected_audio, metadata_json, created_at) VALUES (?, ?, ?, ?, NULL, NULL, ?, ?)',
                (user_id, url, title, duration, metadata_json, datetime.now().isoformat())
            )
            conn.commit()
            return cursor.lastrowid

    def update_session_height(self, session_id, height):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE download_sessions SET selected_height = ? WHERE session_id = ?', (height, session_id))
            conn.commit()

    def update_session_audio(self, session_id, audio):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE download_sessions SET selected_audio = ? WHERE session_id = ?', (audio, session_id))
            conn.commit()

    def get_session(self, session_id):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM download_sessions WHERE session_id = ?', (session_id,))
            row = cursor.fetchone()
            if row:
                return {
                    'session_id': row[0],
                    'user_id': row[1],
                    'url': row[2],
                    'title': row[3],
                    'duration': row[4],
                    'selected_height': row[5],
                    'selected_audio': row[6],
                    'metadata_json': row[7],
                    'created_at': row[8]
                }
            return None
