from flask import Blueprint, request
from app.services.ask_match_service import answer_match_question
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_match_id

ask_bp = Blueprint("ask", __name__, url_prefix="/api/matches")


@ask_bp.route("/<match_id>/ask", methods=["POST"])
def ask_match(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)

    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return error_response("Question is required.", 400)
    if len(question) > 500:
        return error_response("Question must be 500 characters or fewer.", 400)

    answer, err, status = answer_match_question(match_id, question)
    if err:
        return error_response(err, status)

    return success_response({"answer": answer}, 200)
