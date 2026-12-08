from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from core.exceptions import CorruptedPayloadException


@dataclass
class SocialPost(ABC):
    post_id: str
    show_id: int
    raw_text: str
    platform: str
    timestamp: str
    user_reach: int = 100
    username: str = "anonymous"
    sentiment_label: str | None = None
    emotion_label: str | None = None
    sentiment_score: float | None = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if not self.post_id or not isinstance(self.post_id, str):
            raise CorruptedPayloadException("Missing or invalid 'post_id'")
        if not isinstance(self.show_id, int) or self.show_id <= 0:
            raise CorruptedPayloadException("Invalid 'show_id': must be a positive integer")
        if not self.raw_text or not self.raw_text.strip():
            raise CorruptedPayloadException("'raw_text' cannot be empty")
        if self.user_reach < 0:
            raise CorruptedPayloadException("'user_reach' cannot be negative")
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    @abstractmethod
    def calculate_engagement_weight(self) -> float:
        """Polymorphic multiplier used by the Virality Predictor."""

    def to_dict(self) -> dict[str, Any]:
        return {
            "post_id": self.post_id,
            "show_id": self.show_id,
            "raw_text": self.raw_text.strip(),
            "platform": self.platform,
            "timestamp": self.timestamp,
            "user_reach": self.user_reach,
            "username": self.username,
            "engagement_weight": self.calculate_engagement_weight(),
            "sentiment_label": self.sentiment_label,
            "emotion_label": self.emotion_label,
            "sentiment_score": self.sentiment_score,
        }


@dataclass
class TwitterPost(SocialPost):
    retweet_count: int = 0

    def validate(self) -> None:
        super().validate()
        if self.retweet_count < 0:
            raise CorruptedPayloadException("'retweet_count' cannot be negative")

    def calculate_engagement_weight(self) -> float:
        return round(1.0 + (self.retweet_count * 0.05) + (self.user_reach / 50_000), 3)


@dataclass
class RedditPost(SocialPost):
    upvotes: int = 1
    subreddit: str = "r/netflix"

    def validate(self) -> None:
        super().validate()
        if not self.subreddit or not self.subreddit.startswith("r/"):
            raise CorruptedPayloadException("Invalid 'subreddit' format")

    def calculate_engagement_weight(self) -> float:
        net_votes = max(0, self.upvotes)
        return round(1.0 + (net_votes * 0.03) + (self.user_reach / 40_000), 3)


@dataclass
class LetterboxdReview(SocialPost):
    star_rating: float = 3.0

    def validate(self) -> None:
        super().validate()
        if not (0.5 <= self.star_rating <= 5.0):
            raise CorruptedPayloadException("'star_rating' must be between 0.5 and 5.0")

    def calculate_engagement_weight(self) -> float:
        conviction = abs(self.star_rating - 2.5) * 0.4
        return round(1.2 + conviction + (self.user_reach / 60_000), 3)


def create_post_from_dict(payload: dict[str, Any]) -> SocialPost:
    """Factory helper converting raw REST JSON into a validated OOP subclass."""
    if not isinstance(payload, dict):
        raise CorruptedPayloadException("Payload must be a JSON object")

    platform = str(payload.get("platform", "")).lower().strip()
    base_kwargs = {
        "post_id": payload.get("post_id", ""),
        "show_id": payload.get("show_id", 0),
        "raw_text": payload.get("raw_text", ""),
        "platform": platform,
        "timestamp": payload.get("timestamp", ""),
        "user_reach": int(payload.get("user_reach", 100)),
        "username": str(payload.get("username", "anonymous")),
    }

    try:
        if platform == "twitter":
            return TwitterPost(**base_kwargs, retweet_count=int(payload.get("retweet_count", 0)))
        elif platform == "reddit":
            return RedditPost(
                **base_kwargs,
                upvotes=int(payload.get("upvotes", 1)),
                subreddit=str(payload.get("subreddit", "r/netflix")),
            )
        elif platform == "letterboxd":
            return LetterboxdReview(**base_kwargs, star_rating=float(payload.get("star_rating", 3.0)))
        else:
            raise CorruptedPayloadException(f"Unsupported platform: '{platform}'")
    except (TypeError, ValueError) as exc:
        raise CorruptedPayloadException(f"Invalid field data type: {exc}") from exc