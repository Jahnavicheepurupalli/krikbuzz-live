from sqlalchemy import case, func
from app.extensions import db
from app.models.prediction import Prediction
from app.models.user import User


def get_leaderboard(match_id: str):
    rows = (
        db.session.query(
            User.id.label("user_id"),
            User.name.label("username"),
            func.coalesce(func.sum(Prediction.points), 0).label("total_points"),
            func.sum(case((Prediction.points == 10, 1), else_=0)).label("correct_predictions"),
            func.count(Prediction.id).label("total_predictions"),
        )
        .join(Prediction, Prediction.user_id == User.id)
        .filter(Prediction.match_id == match_id, Prediction.status == "scored")
        .group_by(User.id, User.name)
        .order_by(
            func.coalesce(func.sum(Prediction.points), 0).desc(),
            func.sum(case((Prediction.points == 10, 1), else_=0)).desc(),
            User.name.asc(),
        )
        .all()
    )

    leaderboard = []
    for idx, row in enumerate(rows, start=1):
        leaderboard.append(
            {
                "rank": idx,
                "user_id": row.user_id,
                "username": row.username,
                "total_points": int(row.total_points or 0),
                "correct_predictions": int(row.correct_predictions or 0),
                "total_predictions": int(row.total_predictions or 0),
            }
        )
    return leaderboard
