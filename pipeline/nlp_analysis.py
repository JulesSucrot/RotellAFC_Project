from transformers import pipeline as hf_pipeline
from db.database import get_session
from db.models import FeedbackRaw, FeedbackProcessed

# Keywords mapped to topics
TOPIC_KEYWORDS = {
    "presentation": ["presentation", "present"],
    "campaign": ["campaign", "marketing", "strategy"],
    "message": ["message", "concise", "details", "organized"],
    "approach": ["approach", "creative", "fun", "engaging"],
}

NEUTRAL_THRESHOLD = 0.65


def extract_topic(comment: str) -> str:
    text = comment.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return topic
    return "general"


def map_sentiment(label: str, score: float) -> str:
    if score < NEUTRAL_THRESHOLD:
        return "NEUTRAL"
    return label  # POSITIVE or NEGATIVE


def run_nlp_analysis():
    session = get_session()

    already_processed = {fp.id for fp in session.query(FeedbackProcessed).all()}
    feedbacks = (
        session.query(FeedbackRaw)
        .filter(FeedbackRaw.id.notin_(already_processed))
        .all()
    )

    if not feedbacks:
        print("[NLP] Aucun feedback à traiter.")
        session.close()
        return

    print(f"[NLP] Chargement du modèle DistilBERT...")
    sentiment_pipeline = hf_pipeline(
        "sentiment-analysis",
        model="distilbert-base-uncased-finetuned-sst-2-english",
    )

    comments = [fb.comment for fb in feedbacks]
    results = sentiment_pipeline(comments, truncation=True, max_length=512)

    processed = 0
    for fb, result in zip(feedbacks, results):
        raw_label = result["label"]   # POSITIVE or NEGATIVE
        score = result["score"]
        sentiment = map_sentiment(raw_label, score)
        topic = extract_topic(fb.comment)

        fp = FeedbackProcessed(id=fb.id, sentiment=sentiment, score=score, topic=topic)
        session.add(fp)
        processed += 1

    session.commit()
    session.close()
    print(f"[NLP] {processed} feedbacks analysés.")
