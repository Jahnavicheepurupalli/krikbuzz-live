from datetime import datetime, timezone
from app.extensions import db


class Ball(db.Model):
    __tablename__ = "balls"
    __table_args__ = (
        db.UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        db.Index("ix_balls_match_seq", "match_id", "seq"),
        db.Index("ix_balls_match_innings_over", "match_id", "innings", "over_number"),
    )

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(
        db.String(64), db.ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    seq = db.Column(db.Integer, nullable=False)
    innings = db.Column(db.Integer, nullable=False, default=1)
    over_number = db.Column(db.Integer, nullable=False, default=0)
    ball_number = db.Column(db.Integer, nullable=False, default=1)
    batsman = db.Column(db.String(100), nullable=False)
    bowler = db.Column(db.String(100), nullable=False)
    runs = db.Column(db.Integer, nullable=False, default=0)
    extras = db.Column(db.Integer, nullable=False, default=0)
    extra_type = db.Column(db.String(20), nullable=True)
    wicket = db.Column(db.Boolean, nullable=False, default=False)
    legal_delivery = db.Column(db.Boolean, nullable=False, default=True)
    dismissal_type = db.Column(db.String(40), nullable=True)
    ai_commentary = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    match = db.relationship("Match", back_populates="balls")

    def to_dict(self):
        return {
            "id": self.id,
            "match_id": self.match_id,
            "matchId": self.match_id,
            "seq": self.seq,
            "innings": self.innings,
            "over": self.over_number,
            "over_number": self.over_number,
            "ball": self.ball_number,
            "ball_number": self.ball_number,
            "batsman": self.batsman,
            "bowler": self.bowler,
            "runs": self.runs,
            "extras": self.extras,
            "extra_type": self.extra_type,
            "wicket": self.wicket,
            "legal_delivery": self.legal_delivery,
            "dismissal_type": self.dismissal_type,
            "commentary": self.ai_commentary,
            "ai_commentary": self.ai_commentary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def to_ws_payload(self):
        return {
            "type": "ball",
            "seq": self.seq,
            "matchId": self.match_id,
            "innings": self.innings,
            "over": self.over_number,
            "ball": self.ball_number,
            "batsman": self.batsman,
            "bowler": self.bowler,
            "runs": self.runs,
            "extras": self.extras,
            "extra_type": self.extra_type,
            "wicket": self.wicket,
            "legal_delivery": self.legal_delivery,
            "dismissal_type": self.dismissal_type,
            "commentary": self.ai_commentary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
