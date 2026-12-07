def predict_post(text: str) -> tuple[str, str, float]:
    """
    Week 1 Stub: Simulates Model A (Sentiment & Emotion Classifier).
    Must return: (sentiment_label, emotion_label, sentiment_score)
    """
    text_lower = text.lower()
    
    if any(word in text_lower for word in ["masterpiece", "love", "amazing", "hype", "best", "fire"]):
        return ("Positive", "Hype", 0.92)
    elif any(word in text_lower for word in ["boring", "trash", "worst", "hate", "bad", "disappointed"]):
        return ("Negative", "Disappointed", 0.18)
    else:
        return ("Neutral", "Excited", 0.55)


def predict_virality(metrics: dict) -> float:
    """
    Week 1 Stub: Simulates Model B (7-Day Virality Regressor).
    Must return: predicted 7-day views in millions (float)
    """
    velocity = metrics.get("velocity", 50)
    base_views = 25.0 + (velocity * 0.15)
    return round(base_views, 2)