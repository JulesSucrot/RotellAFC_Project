import sys
import os
import json
import asyncio
from contextlib import asynccontextmanager
from datetime import date
from typing import List, Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from transformers import pipeline as hf_pipeline
from sqlalchemy.exc import IntegrityError

from db.database import init_db, get_session
from db.models import FeedbackRaw, FeedbackProcessed
from pipeline.nlp_analysis import extract_topic, map_sentiment

# ── NLP Model (loaded once at startup) ────────────────────────────────────────

sentiment_model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global sentiment_model
    print("[API] Chargement du modèle DistilBERT...")
    sentiment_model = hf_pipeline(
        "sentiment-analysis",
        model="distilbert-base-uncased-finetuned-sst-2-english",
    )
    init_db()
    print("[API] Prêt.")
    yield
    sentiment_model = None


app = FastAPI(
    title="RotellAFC — Feedback Sentiment API",
    description="Analyse de sentiment en streaming des feedbacks KYC",
    version="1.0.0",
    lifespan=lifespan,
)


# ── Schemas ────────────────────────────────────────────────────────────────────

class CommentIn(BaseModel):
    comment: str
    username: Optional[str] = "anonymous"
    campaign_id: Optional[str] = "UNKNOWN"


class BatchCommentsIn(BaseModel):
    comments: List[CommentIn]


class SentimentResult(BaseModel):
    comment: str
    username: str
    campaign_id: str
    sentiment: str
    score: float
    topic: str


# ── Helpers ────────────────────────────────────────────────────────────────────

def analyse_one(item: CommentIn) -> SentimentResult:
    result = sentiment_model(item.comment, truncation=True, max_length=512)[0]
    sentiment = map_sentiment(result["label"], result["score"])
    topic = extract_topic(item.comment)
    return SentimentResult(
        comment=item.comment,
        username=item.username,
        campaign_id=item.campaign_id,
        sentiment=sentiment,
        score=result["score"],
        topic=topic,
    )


def save_to_db(item: CommentIn, result: SentimentResult):
    session = get_session()
    fb = FeedbackRaw(
        username=item.username,
        feedback_date=date.today(),
        campaign_id=item.campaign_id,
        comment=item.comment,
    )
    try:
        session.add(fb)
        session.flush()
        fp = FeedbackProcessed(
            id=fb.id,
            sentiment=result.sentiment,
            score=result.score,
            topic=result.topic,
        )
        session.add(fp)
        session.commit()
    except IntegrityError:
        session.rollback()
    finally:
        session.close()


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.post("/analyze", response_model=SentimentResult, summary="Analyse un seul commentaire")
def analyze_single(item: CommentIn):
    """
    Reçoit un commentaire, retourne immédiatement le sentiment analysé
    et sauvegarde le résultat en base de données.
    """
    if sentiment_model is None:
        raise HTTPException(status_code=503, detail="Modèle NLP non chargé")
    result = analyse_one(item)
    save_to_db(item, result)
    return result


@app.post("/analyze/stream", summary="Analyse une liste de commentaires en streaming (SSE)")
def analyze_stream(batch: BatchCommentsIn):
    """
    Reçoit une liste de commentaires et retourne les résultats
    **en streaming** (Server-Sent Events) : un résultat est émis dès
    qu'un commentaire est traité, sans attendre la fin du batch.
    """
    if sentiment_model is None:
        raise HTTPException(status_code=503, detail="Modèle NLP non chargé")

    def event_generator():
        for item in batch.comments:
            result = analyse_one(item)
            save_to_db(item, result)
            payload = json.dumps(result.model_dump(), ensure_ascii=False)
            yield f"data: {payload}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/feedbacks", summary="Liste tous les feedbacks traités")
def get_feedbacks(limit: int = 50):
    """
    Retourne les derniers feedbacks avec leur sentiment depuis la base de données.
    """
    session = get_session()
    rows = (
        session.query(FeedbackRaw, FeedbackProcessed)
        .join(FeedbackProcessed, FeedbackRaw.id == FeedbackProcessed.id)
        .order_by(FeedbackRaw.id.desc())
        .limit(limit)
        .all()
    )
    session.close()
    return [
        {
            "id": fb.id,
            "username": fb.username,
            "campaign_id": fb.campaign_id,
            "comment": fb.comment,
            "feedback_date": str(fb.feedback_date),
            "sentiment": fp.sentiment,
            "score": fp.score,
            "topic": fp.topic,
        }
        for fb, fp in rows
    ]
