import logging
import random
import threading
import time
from sqlalchemy import func
from app.extensions import db
from app.models.ball import Ball
from app.models.match import Match
from app.services.commentary_service import generate_commentary_async
from app.services.prediction_service import score_completed_over
from app.services.scoring_service import calculate_run_rate, format_overs
from app.services.websocket_service import ws_manager
from app.utils.db_utils import commit_with_retry

logger = logging.getLogger(__name__)

TEAM_PLAYERS = {
    "India": [
        "Rohit Sharma",
        "Virat Kohli",
        "Suryakumar Yadav",
        "Rishabh Pant",
        "Hardik Pandya",
        "Ravindra Jadeja",
        "Axar Patel",
        "Jasprit Bumrah",
        "Arshdeep Singh",
        "Kuldeep Yadav",
        "Mohammed Siraj",
    ],
    "Australia": [
        "Travis Head",
        "David Warner",
        "Mitchell Marsh",
        "Glenn Maxwell",
        "Marcus Stoinis",
        "Tim David",
        "Matthew Wade",
        "Pat Cummins",
        "Mitchell Starc",
        "Adam Zampa",
        "Josh Hazlewood",
    ],
}

DISMISSALS = ["caught", "bowled", "lbw", "run out"]

_sim_lock = threading.Lock()
_sim_thread = None
_sim_running = False
_sim_stop_event = threading.Event()


def _choose_delivery():
    """Return (runs, extras, extra_type, wicket, legal_delivery, dismissal_type)."""
    roll = random.random()
    if roll < 0.05:
        return 0, 1, "wide", False, False, None
    if roll < 0.08:
        runs = random.choice([0, 1, 4])
        return runs, 1, "no-ball", False, False, None
    if roll < 0.11:
        return 0, random.choice([1, 2]), "bye", False, True, None
    if roll < 0.14:
        return 0, random.choice([1, 2]), "leg-bye", False, True, None
    if roll < 0.20:
        return 0, 0, None, True, True, random.choice(DISMISSALS)
    runs = random.choices([0, 1, 2, 3, 4, 6], weights=[28, 34, 14, 2, 14, 8], k=1)[0]
    return runs, 0, None, False, True, None


def generate_next_ball(app, match_id: str = "demo"):
    """Generate, persist, score, and broadcast one delivery for the given match."""
    with app.app_context():
        match = db.session.get(Match, match_id)
        if not match:
            return None

        # Loop innings after 20 overs or 10 wickets
        if match.legal_balls >= 120 or match.wickets >= 10:
            if match.current_innings == 1:
                match.current_innings = 2
            else:
                match.current_innings = 1
            match.total_runs = 0
            match.wickets = 0
            match.legal_balls = 0
            match.current_over = "0.0"
            match.current_run_rate = 0.0
            db.session.commit()

        innings = match.current_innings
        over_number = match.legal_balls // 6
        ball_number = (match.legal_balls % 6) + 1

        max_seq = (
            db.session.query(func.max(Ball.seq)).filter_by(match_id=match_id).scalar() or 0
        )
        next_seq = int(max_seq) + 1

        batting_squad = TEAM_PLAYERS.get(match.batting_team, TEAM_PLAYERS["India"])
        bowling_squad = TEAM_PLAYERS.get(match.bowling_team, TEAM_PLAYERS["Australia"])
        batsman = batting_squad[min(match.wickets, len(batting_squad) - 1)]
        bowler = bowling_squad[over_number % len(bowling_squad)]

        runs, extras, extra_type, wicket, legal_delivery, dismissal = _choose_delivery()

        ball = Ball(
            match_id=match_id,
            seq=next_seq,
            innings=innings,
            over_number=over_number,
            ball_number=ball_number,
            batsman=batsman,
            bowler=bowler,
            runs=runs,
            extras=extras,
            extra_type=extra_type,
            wicket=wicket,
            legal_delivery=legal_delivery,
            dismissal_type=dismissal,
            ai_commentary=None,
        )
        db.session.add(ball)
        db.session.flush()

        # Increment current innings state directly so looped innings never re-sum prior cycles
        match.total_runs = (match.total_runs or 0) + runs + extras
        if wicket:
            match.wickets = (match.wickets or 0) + 1
        if legal_delivery:
            match.legal_balls = (match.legal_balls or 0) + 1
        match.current_over = format_overs(match.legal_balls)
        match.current_run_rate = calculate_run_rate(match.total_runs, match.legal_balls)
        commit_with_retry(db.session)

        # Score predictions if this legal delivery completed an over
        if legal_delivery and (match.legal_balls % 6 == 0):
            score_completed_over(match_id, innings, over_number)

        ws_payload = ball.to_ws_payload()
        ws_payload["score"] = {
            "total_runs": match.total_runs,
            "wickets": match.wickets,
            "legal_balls": match.legal_balls,
            "current_over": match.current_over,
            "current_run_rate": round(match.current_run_rate, 2),
            "current_innings": match.current_innings,
            "batting_team": match.batting_team,
            "bowling_team": match.bowling_team,
        }
        ball_id = ball.id
        ball_data = ball.to_dict()

    # Broadcast immediately without waiting for AI commentary
    ws_manager.broadcast(match_id, ws_payload)

    # Generate AI commentary asynchronously
    t = threading.Thread(
        target=generate_commentary_async,
        args=(app, ball_id, match_id, next_seq, ball_data),
        daemon=True,
    )
    t.start()

    return ball_data


def _simulator_loop(app, interval_seconds: float):
    global _sim_running
    logger.info("Demo match simulator started (interval=%ss)", interval_seconds)
    while not _sim_stop_event.is_set():
        try:
            generate_next_ball(app, "demo")
        except Exception as exc:
            logger.exception("Simulator error: %s", exc)
        _sim_stop_event.wait(interval_seconds)
    _sim_running = False
    logger.info("Demo match simulator stopped")


def start_simulator(app):
    global _sim_thread, _sim_running
    with _sim_lock:
        if _sim_thread and _sim_thread.is_alive():
            return False
        interval = max(1.0, float(app.config.get("SIMULATOR_INTERVAL_SECONDS", 3.0)))
        _sim_stop_event.clear()
        _sim_running = True
        _sim_thread = threading.Thread(
            target=_simulator_loop, args=(app, interval), daemon=True, name="demo-simulator"
        )
        _sim_thread.start()
        return True


def stop_simulator():
    _sim_stop_event.set()


def is_simulator_running() -> bool:
    return bool(_sim_thread and _sim_thread.is_alive() and _sim_running)
