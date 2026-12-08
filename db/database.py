import sqlite3
import threading
from pathlib import Path
from typing import Any
from core.models import SocialPost

DB_PATH = Path(__file__).resolve().parent.parent / "cinepulse.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class DatabaseManager:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self._write_lock = threading.Lock()
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def init_db(self) -> None:
        with self._write_lock:
            conn = self.get_connection()
            try:
                schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
                conn.executescript(schema_sql)
                conn.commit()
            finally:
                conn.close()

    def insert_post_batch(self, posts: list[SocialPost]) -> int:
        """Inserts a batch of validated SocialPost objects in a single transaction."""
        if not posts:
            return 0

        rows=[(p.post_id,p.show_id,
                p.raw_text.strip(),
                p.platform,
                p.username,
                p.user_reach,
                p.calculate_engagement_weight(),
                p.sentiment_label,
                p.emotion_label,
                p.sentiment_score,
                p.timestamp,
            )
            for p in posts
        ]

        with self._write_lock:
            conn = self.get_connection()
            try:
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO SocialPosts (
                        post_id, show_id, raw_text, platform, username,
                        user_reach, engagement_weight, sentiment_label,
                        emotion_label, sentiment_score, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                conn.commit()
                return len(rows)
            finally:
                conn.close()

    def get_all_shows(self) -> list[dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.execute("SELECT * FROM NetflixReleases ORDER BY id ASC")
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_post_count(self, show_id: int | None = None) -> int:
        conn = self.get_connection()
        try:
            if show_id is not None:
                row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM SocialPosts WHERE show_id = ?", (show_id,)
                ).fetchone()
            else:
                row = conn.execute("SELECT COUNT(*) AS cnt FROM SocialPosts").fetchone()
            return int(row["cnt"])
        finally:
            conn.close()


if __name__ == "__main__":
    db = DatabaseManager()
    print("Database initialized successfully!")
    print("Seeded shows:", db.get_all_shows())