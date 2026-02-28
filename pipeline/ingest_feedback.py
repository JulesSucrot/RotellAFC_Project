import json
from datetime import date
from sqlalchemy.exc import IntegrityError
from db.database import get_session
from db.models import FeedbackRaw


def run_feedback_ingestion(json_path: str):
    with open(json_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    session = get_session()
    inserted = 0
    skipped = 0

    for record in records:
        feedback_date = date.fromisoformat(record["feedback_date"])
        fb = FeedbackRaw(
            username=record["username"],
            feedback_date=feedback_date,
            campaign_id=record["campaign_id"],
            comment=record["comment"],
        )
        try:
            session.add(fb)
            session.flush()
            inserted += 1
        except IntegrityError:
            session.rollback()
            skipped += 1

    session.commit()
    session.close()
    print(f"[Feedback] {inserted} insérés, {skipped} ignorés (doublons)")
