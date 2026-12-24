from flask import Blueprint
from app.extensions import db
from app.models.match import Match
from app.services.leaderboard_service import get_leaderboard
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_match_id

leaderboard_bp = Blueprint("leaderboard", __name__, url_prefix="/api/matches")


@leaderboard_bp.route("/<match_id>/leaderboard", methods=["GET"])
def match_leaderboard(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    if not db.session.get(Match, match_id):
        return error_response("Match not found.", 404)

    return success_response({"leaderboard": get_leaderboard(match_id)})
