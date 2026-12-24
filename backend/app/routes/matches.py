from flask import Blueprint, current_app, request
from app.extensions import db
from app.models.ball import Ball
from app.models.match import Match
from app.services.cricket_provider import (
    fetch_current_matches,
    fetch_live_matches,
    fetch_match_info,
    fetch_match_scorecard,
    fetch_schedule,
    fetch_series,
    fetch_series_info,
)
from app.services.scoring_service import get_scorecard_data
from app.services.simulator_service import generate_next_ball
from app.utils.decorators import admin_required
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_match_id

matches_bp = Blueprint("matches", __name__, url_prefix="/api/matches")


@matches_bp.route("", methods=["GET"])
def list_matches():
    include_sim = request.args.get("includeSimulated", "false").lower() == "true"
    query = Match.query.order_by(Match.created_at.asc())
    if not include_sim:
        query = query.filter(Match.id.notin_(["demo", "community"]))
    matches = query.all()
    return success_response({"matches": [m.to_dict() for m in matches]})


@matches_bp.route("/series", methods=["GET"])
def list_series():
    offset_raw = request.args.get("offset", "0")
    try:
        offset = max(0, int(offset_raw))
    except ValueError:
        offset = 0
    return success_response(fetch_series(offset=offset))


@matches_bp.route("/series/<series_id>", methods=["GET"])
def get_series_detail(series_id):
    if not validate_match_id(series_id):
        return error_response("Invalid series ID.", 400)
    return success_response(fetch_series_info(series_id))


@matches_bp.route("/schedule", methods=["GET"])
def get_schedule():
    fmt = request.args.get("format", "all").lower()
    category = request.args.get("category", "all").lower()
    return success_response(fetch_schedule(fmt=fmt, category=category))


@matches_bp.route("/all", methods=["GET"])
def list_all_provider_matches():
    fmt = request.args.get("format", "all").lower()
    category = request.args.get("category", "all").lower()
    return success_response(fetch_current_matches("all", fmt=fmt, category=category))


@matches_bp.route("/live", methods=["GET"])
def list_live_provider_matches():
    fmt = request.args.get("format", "all").lower()
    category = request.args.get("category", "all").lower()
    return success_response(fetch_live_matches(fmt=fmt, category=category))


@matches_bp.route("/upcoming", methods=["GET"])
def list_upcoming_provider_matches():
    fmt = request.args.get("format", "all").lower()
    category = request.args.get("category", "all").lower()
    return success_response(fetch_current_matches("upcoming", fmt=fmt, category=category))


@matches_bp.route("/completed", methods=["GET"])
def list_completed_provider_matches():
    fmt = request.args.get("format", "all").lower()
    category = request.args.get("category", "all").lower()
    return success_response(fetch_current_matches("completed", fmt=fmt, category=category))


@matches_bp.route("/<match_id>", methods=["GET"])
def get_match(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    match = db.session.get(Match, match_id)
    if match:
        return success_response({"match": match.to_dict(), "source": "database"})
    provider_match, state, err = fetch_match_info(match_id)
    if state == "ok" and provider_match:
        return success_response({"match": provider_match, "source": "provider"})
    return error_response(err or "Match not found.", 404)


@matches_bp.route("/<match_id>/balls", methods=["GET"])
def get_balls(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    match = db.session.get(Match, match_id)
    if not match:
        return error_response("Match not found.", 404)

    since_raw = request.args.get("since", "0")
    try:
        since = int(since_raw)
        if since < 0:
            raise ValueError()
    except ValueError:
        return error_response("Query parameter 'since' must be a non-negative integer.", 400)

    balls = (
        Ball.query.filter(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .all()
    )
    return success_response({"balls": [b.to_dict() for b in balls]})


@matches_bp.route("/<match_id>/scorecard", methods=["GET"])
def get_scorecard(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    match = db.session.get(Match, match_id)
    if match:
        innings_raw = request.args.get("innings")
        innings = int(innings_raw) if innings_raw and innings_raw.isdigit() else match.current_innings
        data = get_scorecard_data(match_id, innings)
        return success_response({"match": match.to_dict(), "innings": innings, **data})
    sc, state, err = fetch_match_scorecard(match_id)
    if state == "ok" and sc:
        return success_response({"source": "provider", "scorecard": sc})
    return error_response(err or "Scorecard unavailable for this match.", 404)


@matches_bp.route("/<match_id>/simulate", methods=["POST"])
@admin_required
def simulate_ball(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    match = db.session.get(Match, match_id)
    if not match:
        return error_response("Match not found.", 404)

    ball = generate_next_ball(current_app._get_current_object(), match_id)
    if not ball:
        return error_response("Unable to simulate delivery.", 500)
    return success_response({"ball": ball}, 201)
