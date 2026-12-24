import threading
import time
from collections import defaultdict, deque
from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.extensions import db
from app.models.chat import ChatMessage
from app.models.match import Match
from app.services.moderation_service import moderate_message
from app.services.websocket_service import ws_manager
from app.utils.db_utils import commit_with_retry
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_chat_text, validate_match_id

chat_bp = Blueprint("chat", __name__, url_prefix="/api/matches")

# Generous anti-flood protection so fans can chat freely
_rate_lock = threading.Lock()
_user_timestamps = defaultdict(deque)
RATE_LIMIT_MAX = 30
RATE_LIMIT_WINDOW_SECONDS = 10.0


def _check_rate_limit(user_id: int) -> bool:
    now = time.monotonic()
    with _rate_lock:
        q = _user_timestamps[user_id]
        while q and now - q[0] >= RATE_LIMIT_WINDOW_SECONDS:
            q.popleft()
        if len(q) >= RATE_LIMIT_MAX:
            return False
        q.append(now)
        return True


def reset_rate_limits():
    with _rate_lock:
        _user_timestamps.clear()


@chat_bp.route("/<match_id>/chat", methods=["GET"])
def get_chat_messages(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    if not db.session.get(Match, match_id):
        return error_response("Match not found.", 404)

    messages = (
        ChatMessage.query.filter(
            ChatMessage.match_id == match_id,
            ChatMessage.moderation_status.in_(["approved", "approved_fallback"]),
        )
        .order_by(ChatMessage.created_at.desc())
        .limit(100)
        .all()
    )
    messages.reverse()
    return success_response(
        {
            "messages": [m.to_dict() for m in messages],
            "online_count": ws_manager.count(match_id),
        }
    )


@chat_bp.route("/<match_id>/chat", methods=["POST"])
@jwt_required()
def post_chat_message(match_id):
    if not validate_match_id(match_id):
        return error_response("Invalid match ID.", 400)
    if not db.session.get(Match, match_id):
        return error_response("Match not found.", 404)

    user_id = int(get_jwt_identity())
    if not _check_rate_limit(user_id):
        return error_response("You are sending messages too quickly. Please pause a moment.", 429)

    data = request.get_json(silent=True) or {}
    ok, result = validate_chat_text(data.get("text"))
    if not ok:
        return error_response(result, 400)

    allowed, reason, mod_status = moderate_message(result)
    if not allowed:
        return error_response(reason, mod_status)

    msg = ChatMessage(
        user_id=user_id,
        match_id=match_id,
        message=result,
        moderation_status="approved",
    )
    db.session.add(msg)
    commit_with_retry(db.session)

    payload = msg.to_dict()
    ws_manager.broadcast(match_id, {"type": "chat", "message": payload})
    return success_response({"message": payload}, 201)
