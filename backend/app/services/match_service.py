from app.extensions import db
from app.models.match import Match


def ensure_community_room() -> Match:
    """Dedicated room row for global Fan Chat so chat is decoupled from the demo match."""
    room = db.session.get(Match, "community")
    if not room:
        room = Match(
            id="community",
            name="Global Cricket Fan Community",
            team_a="Fans",
            team_b="Community",
            status="OPEN",
            current_innings=1,
            total_runs=0,
            wickets=0,
            legal_balls=0,
            current_over="0.0",
            current_run_rate=0.0,
        )
        db.session.add(room)
        db.session.commit()
    return room


def ensure_demo_match() -> Match:
    match = db.session.get(Match, "demo")
    if not match:
        match = Match(
            id="demo",
            name="India vs Australia – Live T20",
            team_a="India",
            team_b="Australia",
            status="LIVE",
            current_innings=1,
            total_runs=0,
            wickets=0,
            legal_balls=0,
            current_over="0.0",
            current_run_rate=0.0,
        )
        db.session.add(match)
        db.session.commit()
    return match
