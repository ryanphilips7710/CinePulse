# CinePulse

**Real-Time Netflix Release Sentiment Tracker & Virality Predictor**

> High-throughput social stream ingestion, Mutex-locked OS concurrency, dual NLP/ML intelligence, and 7-day viewership forecasting.

**Domains:** `OS` · `DBMS` · `Networks` · `OOP` · `AI/ML`

---

## Overview

**CinePulse** is a real-time social media analytics and prediction system built to measure how the internet reacts the exact moment Netflix drops a major show or movie (such as *Stranger Things* or *Squid Game*) and to forecast whether that release will go viral within its first seven days.

### The Challenge: Why Premiere-Night Analytics Fail
* **Massive Reaction Spikes:** Millions of reviews, memes, and reactions flood X (Twitter), Reddit, and Letterboxd within minutes of a drop.
* **Batch Pipelines Lag:** Hourly batch jobs miss early viral momentum and sudden backlash.
* **Naive Servers Bottleneck:** Running heavy ML inference inside synchronous HTTP routes drops incoming connections under load.

### The CinePulse Solution
CinePulse decouples fast HTTP ingestion (`< 5 ms`, `HTTP 202 Accepted`) from background AI inference using Mutex-locked Producer-Consumer bounded queues, batched SQL writes with composite indexing, and a two-stage Machine Learning pipeline feeding a live dashboard.

---

## System Architecture & End-to-End Workflow

```text
1. Simulator        2. FastAPI             3. Mutex Queue         4. AI Workers          5. SQL & Live UI
[Faker + Replay] -> [OOP Validation]    -> [Bounded Buffer]    -> [Dual ML Pipeline] -> [Indexed DB & Dashboard]
(30–500+ posts/s)   (POST, HTTP 202 <5ms)  (deque max 5,000)      (4–8 worker threads)   (WAL + Chart.js polling)
```

1. **Traffic Simulator (`db/simulator.py`)**
   * Multi-threaded Python simulator using `Faker` and `ThreadPoolExecutor` to replay real movie review text with synthetic user handles, UUIDs, and timestamps.
   * Supports normal traffic (**30–50 posts/sec**), premiere-night spikes (**500+ posts/sec**), and fault-injection mode (corrupted packets) to test concurrency and error handling.
2. **FastAPI Ingestion & OOP Validation**
   * Incoming JSON payloads hit `POST /api/v1/stream-posts` and are mapped to an OOP class hierarchy (`TwitterPost`, `RedditPost`, `LetterboxdReview` inheriting from abstract base class `SocialPost`, polymorphically overriding `calculate_engagement_weight()`).
   * Missing or invalid fields raise `CorruptedPayloadException` (`HTTP 400`).
   * Valid posts are queued and acknowledged with `HTTP 202 Accepted` in **< 5 ms**.
3. **Mutex-Locked Bounded Queue**
   * Validated posts enter a shared in-memory `collections.deque` capped at **5,000 items**, synchronized with `threading.Lock()` and `threading.Condition()` to prevent race conditions, lost posts, or duplicate processing.
   * When traffic exceeds capacity, `BufferOverflowException` returns `HTTP 503 Service Unavailable` to signal backpressure cleanly.
4. **AI/ML Worker Pool (Dual ML Pipeline)**
   * A pool of **4–8 background worker threads** drains batches from the queue through two ML models:
     * **Model A — NLP Sentiment & Emotion Classifier:** `TF-IDF` + `Logistic Regression` classifying **Sentiment** (`Positive`, `Neutral`, `Negative`) and **Emotion** (`Hype`, `Excited`, `Angry`, `Disappointed`) in **< 2 ms** per post.
     * **Model B — 7-Day Virality Predictor:** `Random Forest Regressor` (100 decision trees) analyzing first-24-hour velocity (posts/hour), positive sentiment ratio, weighted user reach (retweets, upvotes, star ratings), and show genre to forecast total 7-day Netflix views (in millions).
5. **Indexed SQL Database**
   * Consumer threads batch **50–100 scored posts** per transaction using `executemany()`.
   * Normalized schema across three tables: `NetflixReleases`, `SocialPosts`, and `HourlyAggregates`.
   * Configured with **SQLite WAL mode** (or MySQL) so dashboard reads never block background writes, plus a composite B-Tree index on `(show_id, timestamp DESC)` to keep queries **< 50 ms** even past 1 million rows.
6. **Live Web Dashboard & System Profiler**
   * Dark-themed **HTML5 / CSS3 / Vanilla JS + Chart.js** dashboard served directly by FastAPI on the same origin (avoiding CORS issues).
   * Polls `GET /api/v1/sentiment/live` and `GET /api/v1/predictions/virality` every **2 seconds** via `fetch()` and updates existing Chart.js instances with `chart.update()` for flicker-free rendering.
   * Background `psutil` profiler logs live CPU and RAM telemetry.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend & OS Concurrency** | Python, FastAPI, Uvicorn, `threading.Lock`, `threading.Condition`, `collections.deque`, `psutil` |
| **Database & Stream Simulator** | SQLite (WAL mode) / MySQL, `Faker`, `ThreadPoolExecutor` |
| **AI / Machine Learning** | `scikit-learn`, TF-IDF, Logistic Regression, Random Forest Regressor |
| **Frontend Live Dashboard** | Semantic HTML5, CSS3, Vanilla JavaScript (ES6 `fetch()`), Chart.js |

---

## Quick Start & Local Setup

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/<your-username>/CinePulse.git
cd CinePulse
python -m venv env

# Activate virtual environment:
# Windows:
env\Scripts\activate
# macOS / Linux:
source env/bin/activate

pip install -r requirements.txt
```

### 2. Run the FastAPI Server & Live Dashboard
```bash
uvicorn server.app:app --reload --port 8000
```
* **Live Dashboard:** `http://127.0.0.1:8000/`
* **Interactive API Docs (Swagger):** `http://127.0.0.1:8000/docs`

### 3. Run the Stream Simulator (In a Second Terminal)
```bash
# Normal steady traffic (40 posts/sec)
python db/simulator.py --rate 40 --duration 60 --corrupt-rate 0.02

# Premiere-night spike stress test (500 posts/sec)
python db/simulator.py --rate 500 --duration 20 --workers 20 --corrupt-rate 0.05
```

---

## Repository Structure

```text
CinePulse/
├── core/          # Shared OOP models & custom exceptions
├── db/            # SQLite/MySQL schema, batch DB writer & stream simulator
├── server/        # FastAPI app, Mutex-locked queue, worker pool & psutil profiler
├── ml/            # Sentiment/Emotion & Virality ML training + inference wrappers
├── frontend/      # HTML5, CSS3, Vanilla JS & Chart.js live dashboard
├── documents/     # Project presentation decks & viva companion guide
└── tests/         # Concurrency & SQL indexing benchmark scripts
```

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/stream-posts` | Ingests social media posts (`202 Accepted`, `400` on `CorruptedPayloadException`, `503` on `BufferOverflowException`) |
| `GET` | `/api/v1/sentiment/live` | Returns live sentiment and emotion aggregates for the dashboard |
| `GET` | `/api/v1/predictions/virality` | Returns the Random Forest 7-day viewership forecast (in millions) |

---

## Target Benchmarks & Success Criteria

* **500+ posts/sec** burst ingestion throughput
* **< 5 ms** API ingestion latency (`HTTP 202`)
* **< 50 ms** indexed SQL dashboard query latency (even past 1M+ rows)
* **0** race conditions via Mutex-locked Producer-Consumer synchronization
* **2-Stage** ML pipeline (`< 2 ms`/post NLP classification + 7-day Random Forest forecast)

---

## Team & Division of Work

| Team Member | ID | Primary Domain | Core Deliverables & Ownership |
| :--- | :--- | :--- | :--- |
| **Ryan Thomas Philips** | `2562163` | DBMS & Stream Simulator | Normalized SQL schema (`NetflixReleases`, `SocialPosts`, `HourlyAggregates`), composite indexing, batch `executemany()` writers, multi-threaded `Faker` + replay simulator with spike & fault-injection modes |
| **Alex Tom Joby** | `2562126` | OS Concurrency, OOP Core & REST API | FastAPI server & REST endpoints, Mutex-locked Producer-Consumer bounded queue & worker thread pool, OOP `SocialPost` hierarchy & custom exceptions, `psutil` CPU/RAM telemetry |
| **Ajil Shijo John** | `2562124` | AI/ML Pipeline & Frontend Dashboard | NLP dataset cleaning, Model A (TF-IDF + Logistic Regression) & Model B (Random Forest Virality Regressor) training/export, responsive HTML5/CSS3/Vanilla JS + Chart.js live dashboard |

---

## 3-Month Execution Roadmap

* **Month 1 — Walking Skeleton:** Freeze contracts, build SQL tables, FastAPI base, and dummy ML models.
* **Month 2 — Concurrency & AI:** Implement Mutex queue and worker pool; train NLP and Random Forest models.
* **Month 3 — UI & Stress Tests:** Build HTML/CSS/JS dashboard, run spike benchmarks, and verify SQL indexing proofs.

---

## Project Documents

* [CinePulse Idea Presentation (PDF)](documents/CinePulse%20Idea%20Presentation.pdf)
* [CinePulse Idea Presentation (PPTX)](documents/CinePulse%20Idea%20Presentation.pptx)
* [CinePulse Presentation & Viva Companion Guide (PDF)](documents/CinePulse%20Presentation%20%26%20Viva%20Companion%20Guide.pdf)