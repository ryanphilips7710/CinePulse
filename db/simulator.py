import argparse
import random
import time
from datetime import datetime, timezone
from typing import Any
import requests
from faker import Faker
from core.models import create_post_from_dict

fake = Faker()
DEFAULT_API_URL = "http://127.0.0.1:8000/api/v1/stream-posts"

SHOWS = [
    {"id": 101, "name": "Stranger Things S5"},
    {"id": 102, "name": "Squid Game S3"},
    {"id": 103, "name": "Wednesday S2"},
]

REVIEW_TEMPLATES = [
    "Just binged {show} in one sitting, absolute masterpiece!!",
    "The pacing in {show} fell off hard after episode 3 tbh",
    "Why is nobody talking about that plot twist in {show}??",
    "Honestly {show} was mid, expected way better from Netflix.",
    "10/10 cinematography and soundtrack on {show}, instant classic.",
    "Cancel my plans, {show} just dropped and I am locked in.",
    "Episode 1 of {show} gave me goosebumps, cannot stop watching.",
    "The ending of {show} completely ruined the buildup.",
]


def generate_payload(corrupt_rate: float = 0.0) -> dict[str, Any]:
    show = random.choice(SHOWS)
    platform = random.choices(["twitter", "reddit", "letterboxd"], weights=[0.5, 0.3, 0.2])[0]

    if random.random() < corrupt_rate:
        return {"platform": platform, "show_id": show["id"], "raw_text": ""}

    payload: dict[str, Any] = {
        "post_id": fake.uuid4(),
        "show_id": show["id"],
        "platform": platform,
        "username": fake.user_name(),
        "raw_text": random.choice(REVIEW_TEMPLATES).format(show=show["name"]),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_reach": random.randint(50, 100_000),
    }

    if platform == "twitter":
        payload["retweet_count"] = int(random.paretovariate(1.5))
    elif platform == "reddit":
        payload["upvotes"] = random.randint(-20, 4500)
        payload["subreddit"] = random.choice(["r/netflix", "r/television", "r/movies"])
    elif platform == "letterboxd":
        payload["star_rating"] = random.choice([0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0])

    return payload


def run_simulator(rate: int, duration: int, corrupt_rate: float, dry_run: bool, api_url: str) -> None:
    delay = 1.0 / max(1, rate)
    total_sent = 0
    end_time = time.time() + duration

    print(f"Starting simulator | Rate: {rate} posts/sec | Dry-run: {dry_run}")
    while time.time() < end_time:
        payload = generate_payload(corrupt_rate)
        if dry_run:
            # Verify locally against shared OOP contract
            post = create_post_from_dict(payload)
            print(f"[DRY-RUN OK] {post.platform:10s} | Show {post.show_id} | Weight {post.calculate_engagement_weight()} | {post.raw_text[:45]}...")
        else:
            try:
                resp = requests.post(api_url, json=payload, timeout=2.0)
                print(f"[HTTP {resp.status_code}] {payload['platform']} -> {payload['post_id'][:8]}")
            except requests.RequestException as exc:
                print(f"[NETWORK ERROR] {exc}")

        total_sent += 1
        time.sleep(delay)

    print(f"Completed! Total posts generated: {total_sent}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CinePulse Week 1 Stream Simulator")
    parser.add_argument("--rate", type=int, default=5, help="Posts per second")
    parser.add_argument("--duration", type=int, default=10, help="Duration in seconds")
    parser.add_argument("--corrupt-rate", type=float, default=0.0, help="Fraction of malformed payloads")
    parser.add_argument("--dry-run", action="store_true", help="Validate locally without HTTP server")
    parser.add_argument("--url", type=str, default=DEFAULT_API_URL, help="FastAPI ingestion endpoint")
    args = parser.parse_args()

    run_simulator(args.rate, args.duration, args.corrupt_rate, args.dry_run, args.url)