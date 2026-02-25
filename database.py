import aiosqlite
import os
from config import Config

class DatabaseManager:
    def __init__(self):
        self.db_path = Config.DB_PATH
        self._ensure_db_directory()

    def _ensure_db_directory(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    async def connect(self):
        return await aiosqlite.connect(self.db_path)

    async def create_tables(self):
        async with aiosqlite.connect(self.db_path) as db:
            # Table for Intents and Responses
            await db.execute('''
                CREATE TABLE IF NOT EXISTS intents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    response_template TEXT NOT NULL,
                    language TEXT DEFAULT 'uz'
                )
            ''')

            # NEW: Knowledge Base table for semantic search
            await db.execute('''
                CREATE TABLE IF NOT EXISTS knowledge_base (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    intent TEXT NOT NULL,
                    language TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(intent, language, question)
                )
            ''')
            
            # Index for faster search
            await db.execute('''
                CREATE INDEX IF NOT EXISTS idx_kb_intent_lang 
                ON knowledge_base(intent, language)
            ''')

            # Table for User Conversations / State
            await db.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    language TEXT DEFAULT 'uz',
                    last_interaction_ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    manual_mode_until TIMESTAMP
                )
            ''')
            
            # Table for analytics/logs
            await db.execute('''
                CREATE TABLE IF NOT EXISTS message_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    message_text TEXT,
                    detected_intent TEXT,
                    language_detected TEXT,
                    response_sent TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Conversation history
            await db.execute('''
                CREATE TABLE IF NOT EXISTS conversation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    detected_intent TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await db.commit()
            print("Database tables created successfully.")

    async def add_intent(self, name, response, lang='uz'):
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute(
                    "INSERT OR REPLACE INTO intents (name, response_template, language) VALUES (?, ?, ?)",
                    (name, response, lang)
                )
                await db.commit()
            except Exception as e:
                print(f"Error adding intent {name}: {e}")

    async def get_response(self, intent_name, lang='uz'):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT response_template FROM intents WHERE name = ? AND language = ?",
                (intent_name, lang)
            )
            row = await cursor.fetchone()
            return row[0] if row else None

    # NEW: Knowledge Base methods for semantic search
    async def add_knowledge(self, intent: str, lang: str, question: str, answer: str):
        """Добавить запись в базу знаний"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute('''
                    INSERT OR REPLACE INTO knowledge_base (intent, language, question, answer)
                    VALUES (?, ?, ?, ?)
                ''', (intent, lang, question, answer))
                await db.commit()
                print(f"✅ Added knowledge: {intent} ({lang})")
            except Exception as e:
                print(f"❌ Error adding knowledge: {e}")

    async def get_all_knowledge(self):
        """Получить всю базу знаний для векторизации"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                SELECT id, intent, language, question, answer 
                FROM knowledge_base
                ORDER BY intent, language
            ''')
            rows = await cursor.fetchall()
            return [{
                'id': r[0],
                'intent': r[1],
                'lang': r[2],
                'question': r[3],
                'answer': r[4]
            } for r in rows]

    async def get_knowledge_count(self):
        """Количество записей в базе знаний"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('SELECT COUNT(*) FROM knowledge_base')
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def set_manual_mode(self, user_id, until_timestamp):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR REPLACE INTO users (user_id, manual_mode_until) VALUES (?, ?)",
                (user_id, until_timestamp)
            )
            await db.commit()

    async def get_manual_mode(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT manual_mode_until FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            return row[0] if row else None

    async def update_user(self, user_id, username, first_name, lang=None):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT language FROM users WHERE user_id = ?", (user_id,))
            row = await cursor.fetchone()
            
            existing_lang = row[0] if row else 'uz'
            new_lang = lang if lang else existing_lang
            
            await db.execute('''
                INSERT INTO users (user_id, username, first_name, language, last_interaction_ts)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                language = excluded.language,
                last_interaction_ts = CURRENT_TIMESTAMP
            ''', (user_id, username, first_name, new_lang))
            await db.commit()

    async def get_user_language(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT language FROM users WHERE user_id = ?", (user_id,))
            row = await cursor.fetchone()
            return row[0] if row else None

    async def log_message(self, user_id, message_text, intent, detected_lang, response_sent):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT INTO message_logs (user_id, message_text, detected_intent, language_detected, response_sent)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, message_text, intent, detected_lang, response_sent))
            await db.commit()

    async def get_stats_dau(self):
        """Returns unique users active in the last 24h"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                SELECT COUNT(DISTINCT user_id) 
                FROM message_logs 
                WHERE timestamp > datetime('now', '-24 hours')
            ''')
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_stats_top_intents(self, limit=5):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(f'''
                SELECT detected_intent, COUNT(*) as count
                FROM message_logs
                WHERE timestamp > datetime('now', '-24 hours')
                GROUP BY detected_intent
                ORDER BY count DESC
                LIMIT {limit}
            ''')
            return await cursor.fetchall()
    
    async def get_all_users(self):
        """For broadcast"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT user_id FROM users")
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def save_conversation_turn(self, user_id, role, message, intent=None):
        """Сохраняем сообщение в историю"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                INSERT INTO conversation_history (user_id, role, message, detected_intent)
                VALUES (?, ?, ?, ?)
            ''', (user_id, role, message, intent))
            await db.commit()

    async def get_conversation_history(self, user_id, limit=5):
        """Получаем последние N сообщений"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute('''
                SELECT role, message, detected_intent, timestamp
                FROM conversation_history
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (user_id, limit))
            
            rows = await cursor.fetchall()
            
            return [{
                'role': r[0],
                'message': r[1],
                'intent': r[2],
                'timestamp': r[3]
            } for r in reversed(rows)]

db = DatabaseManager()
