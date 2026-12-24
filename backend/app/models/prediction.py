from datetime import datetime, timezone
from app.extensions import db


class Prediction(db.Model):
    __tablename__ = "predictions"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over_number",
            name="uq_predictions_user_match_innings_over",
        ),
        db.Index("ix_predictions_match_innings_over", "match_id", "innings", "over_number"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    match_id = db.Column(
        db.String(64), db.ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    innings = db.Column(db.Integer, nullable=False)
    over_number = db.Column(db.Integer, nullable=False)
    bucket = db.Column(db.String(10), nullable=False)
    actual_runs = db.Column(db.Integer, nullable=True)
    points = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship("User", back_populates="predictions")
    match = db.relationship("Match", back_populates="predictions")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "match_id": self.match_id,
            "innings": self.innings,
            "over": self.over_number,
            "over_number": self.over_number,
            "bucket": self.bucket,
            "actual_runs": self.actual_runs,
            "points": self.points,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
