import logging
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models.ball import Ball
from app.models.match import Match
from app.models.prediction import Prediction
from app.utils.db_utils import commit_with_retry
from app.utils.validators import VALID_BUCKETS

logger = logging.getLogger(__name__)
BUCKET_INDEX = {b: i for i, b in enumerate(VALID_BUCKETS)}


def bucket_for_runs(runs: int) -> str:
    if runs <= 5:
        return "0-5"
    if runs <= 10:
        return "6-10"
    return "11+"


def calculate_points(predicted_bucket: str, actual_bucket: str) -> int:
    if predicted_bucket == actual_bucket:
        return 10
    if abs(BUCKET_INDEX[predicted_bucket] - BUCKET_INDEX[actual_bucket]) == 1:
        return 3
    return 0


def current_over_index(match: Match) -> int:
    """0-based over currently in progress (e.g. 0.0..0.5 -> 0, 1.0..1.5 -> 1)."""
    return match.legal_balls // 6


def submit_prediction(user_id: int, match_id: str, innings: int, over_number: int, bucket: str):
    match = db.session.get(Match, match_id)
    if not match:
        return None, "Match not found.", 404

    if bucket not in VALID_BUCKETS:
        return None, "Invalid bucket. Choose one of: 0-5, 6-10, 11+.", 400

    if not isinstance(innings, int) or innings not in (1, 2):
        return None, "Innings must be 1 or 2.", 400

    if not isinstance(over_number, int) or over_number < 0:
        return None, "Over number must be a non-negative integer.", 400

    # Lock predictions once the target over has started (or passed)
    if innings < match.current_innings:
        return None, "Predictions are locked for completed innings.", 409
    if innings == match.current_innings and over_number <= current_over_index(match):
        return None, f"Predictions are locked for over {over_number}.", 409

    existing = Prediction.query.filter_by(
        user_id=user_id, match_id=match_id, innings=innings, over_number=over_number
    ).first()
    if existing:
        return None, "You have already submitted a prediction for this over.", 409

    pred = Prediction(
        user_id=user_id,
        match_id=match_id,
        innings=innings,
        over_number=over_number,
        bucket=bucket,
        points=0,
        status="pending",
    )
    db.session.add(pred)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        logger.warning("Prediction IntegrityError: %s", exc.orig)
        dup = Prediction.query.filter_by(
            user_id=user_id, match_id=match_id, innings=innings, over_number=over_number
        ).first()
        if dup:
            return dup, "Duplicate prediction for this over.", 409
        return None, "Database constraint error while saving prediction.", 500
    except Exception as exc:
        db.session.rollback()
        logger.exception("Unexpected error saving prediction: %s", exc)
        return None, "Unable to save prediction right now.", 500

    return pred, None, 201


def score_completed_over(match_id: str, innings: int, over_number: int) -> int:
    """Idempotently score all pending predictions for a completed over."""
    pending = Prediction.query.filter_by(
        match_id=match_id, innings=innings, over_number=over_number, status="pending"
    ).all()
    if not pending:
        return 0

    balls = Ball.query.filter_by(
        match_id=match_id, innings=innings, over_number=over_number
    ).all()
    actual_runs = sum((b.runs or 0) + (b.extras or 0) for b in balls)
    actual_bucket = bucket_for_runs(actual_runs)

    for pred in pending:
        pred.actual_runs = actual_runs
        pred.points = calculate_points(pred.bucket, actual_bucket)
        pred.status = "scored"

    commit_with_retry(db.session)
    return len(pending)
