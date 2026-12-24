from app.models.ball import Ball
from app.models.match import Match


def format_overs(legal_balls: int) -> str:
    completed_overs = legal_balls // 6
    balls_in_over = legal_balls % 6
    return f"{completed_overs}.{balls_in_over}"


def calculate_run_rate(total_runs: int, legal_balls: int) -> float:
    if legal_balls <= 0:
        return 0.0
    overs = legal_balls / 6.0
    return round(total_runs / overs, 2)


def recompute_match_score(match: Match):
    """Recompute match scoreboard strictly from persisted Ball records for current innings."""
    balls = (
        Ball.query.filter_by(match_id=match.id, innings=match.current_innings)
        .order_by(Ball.seq.asc())
        .all()
    )
    total_runs = sum((b.runs or 0) + (b.extras or 0) for b in balls)
    wickets = sum(1 for b in balls if b.wicket)
    legal_balls = sum(1 for b in balls if b.legal_delivery)

    match.total_runs = total_runs
    match.wickets = wickets
    match.legal_balls = legal_balls
    match.current_over = format_overs(legal_balls)
    match.current_run_rate = calculate_run_rate(total_runs, legal_balls)
    return match


def get_scorecard_data(match_id: str, innings: int = None):
    query = Ball.query.filter_by(match_id=match_id)
    if innings is not None:
        query = query.filter_by(innings=innings)
    balls = query.order_by(Ball.seq.asc()).all()

    batting = {}
    bowling = {}
    extras_total = 0

    for b in balls:
        bat = batting.setdefault(
            b.batsman, {"name": b.batsman, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "out": False}
        )
        # Wide does not count as ball faced by batsman
        if b.extra_type != "wide":
            bat["balls"] += 1
        # Byes/leg-byes don't count as batsman runs
        if b.extra_type not in ("bye", "leg-bye"):
            bat["runs"] += b.runs or 0
            if b.runs == 4:
                bat["fours"] += 1
            elif b.runs == 6:
                bat["sixes"] += 1
        if b.wicket:
            bat["out"] = True

        bowl = bowling.setdefault(
            b.bowler, {"name": b.bowler, "legal_balls": 0, "runs": 0, "wickets": 0}
        )
        if b.legal_delivery:
            bowl["legal_balls"] += 1
        if b.extra_type not in ("bye", "leg-bye"):
            bowl["runs"] += (b.runs or 0) + (b.extras or 0)
        if b.wicket:
            bowl["wickets"] += 1

        extras_total += b.extras or 0

    batting_list = []
    for entry in batting.values():
        sr = round((entry["runs"] / entry["balls"]) * 100, 1) if entry["balls"] > 0 else 0.0
        batting_list.append({**entry, "strike_rate": sr})
    batting_list.sort(key=lambda x: x["runs"], reverse=True)

    bowling_list = []
    for entry in bowling.values():
        overs = format_overs(entry["legal_balls"])
        econ = calculate_run_rate(entry["runs"], entry["legal_balls"])
        bowling_list.append({**entry, "overs": overs, "economy": econ})
    bowling_list.sort(key=lambda x: (-x["wickets"], x["economy"]))

    return {
        "batting": batting_list,
        "bowling": bowling_list,
        "extras": extras_total,
    }
