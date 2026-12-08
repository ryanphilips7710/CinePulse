PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS NetflixReleases (
    id INTEGER PRIMARY KEY,
    show_name TEXT NOT NULL,
    genre TEXT NOT NULL,
    release_date TEXT NOT NULL,
    viewership_target REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS SocialPosts (
    post_id TEXT PRIMARY KEY,
    show_id INTEGER NOT NULL,
    raw_text TEXT NOT NULL,
    platform TEXT NOT NULL,
    username TEXT NOT NULL,
    user_reach INTEGER NOT NULL,
    engagement_weight REAL NOT NULL,
    sentiment_label TEXT,
    emotion_label TEXT,
    sentiment_score REAL,
    timestamp TEXT NOT NULL,
    FOREIGN KEY (show_id) REFERENCES NetflixReleases(id)
);

CREATE TABLE IF NOT EXISTS HourlyAggregates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    show_id INTEGER NOT NULL,
    hour_bucket TEXT NOT NULL,
    post_count INTEGER DEFAULT 0,
    positive_count INTEGER DEFAULT 0,
    neutral_count INTEGER DEFAULT 0,
    negative_count INTEGER DEFAULT 0,
    avg_sentiment REAL DEFAULT 0.0,
    avg_engagement REAL DEFAULT 1.0,
    UNIQUE(show_id, hour_bucket),
    FOREIGN KEY (show_id) REFERENCES NetflixReleases(id)
);

-- Composite B-Tree index for fast live dashboard queries
CREATE INDEX IF NOT EXISTS idx_posts_show_time
ON SocialPosts(show_id, timestamp DESC);

-- Seed starter shows for Week 1 testing
INSERT OR IGNORE INTO NetflixReleases (id, show_name, genre, release_date, viewership_target) VALUES
(101, 'Stranger Things S5', 'Sci-Fi Horror', '2026-11-26', 140.0),
(102, 'Squid Game S3', 'Thriller', '2026-12-01', 165.0),
(103, 'Wednesday S2', 'Supernatural Comedy', '2026-12-05', 110.0);