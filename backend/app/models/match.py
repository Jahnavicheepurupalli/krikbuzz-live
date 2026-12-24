from datetime import datetime, timezone
from app.extensions import db


class Match(db.Model):
    __tablename__ = "matches"

    id = db.Column(db.String(64), primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    team_a = db.Column(db.String(100), nullable=False)
    team_b = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="LIVE")
    current_innings = db.Column(db.Integer, nullable=False, default=1)
    total_runs = db.Column(db.Integer, nullable=False, default=0)
    wickets = db.Column(db.Integer, nullable=False, default=0)
    legal_balls = db.Column(db.Integer, nullable=False, default=0)
    current_over = db.Column(db.String(16), nullable=False, default="0.0")
    current_run_rate = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    balls = db.relationship("Ball", back_populates="match", lazy="dynamic")
    predictions = db.relationship("Prediction", back_populates="match", lazy="dynamic")
    chat_messages = db.relationship("ChatMessage", back_populates="match", lazy="dynamic")

    @property
    def batting_team(self):
        return self.team_a if self.current_innings == 1 else self.team_b

    @property
    def bowling_team(self):
        return self.team_b if self.current_innings == 1 else self.team_a

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "team_a": self.team_a,
            "team_b": self.team_b,
            "batting_team": self.batting_team,
            "bowling_team": self.bowling_team,
            "status": self.status,
            "current_innings": self.current_innings,
            "total_runs": self.total_runs,
            "wickets": self.wickets,
            "legal_balls": self.legal_balls,
            "current_over": self.current_over,
            "current_run_rate": round(self.current_run_rate, 2),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
