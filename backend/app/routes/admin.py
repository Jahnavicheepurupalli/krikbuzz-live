from flask import Blueprint
from app.models.ball import Ball
from app.models.chat import ChatMessage
from app.models.match import Match
from app.models.user import User
from app.services.simulator_service import is_simulator_running
from app.services.websocket_service import ws_manager
from app.utils.decorators import admin_required
from app.utils.responses import success_response

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def admin_dashboard():
    matches = Match.query.all()
    users = User.query.order_by(User.created_at.desc()).limit(50).all()
    recent_chat = ChatMessage.query.order_by(ChatMessage.created_at.desc()).limit(25).all()
    total_balls = Ball.query.count()

    return success_response(
        {
            "simulator_running": is_simulator_running(),
            "connected_clients": ws_manager.count(),
            "total_deliveries": total_balls,
            "total_users": User.query.count(),
            "matches": [m.to_dict() for m in matches],
            "users": [u.to_dict() for u in users],
            "recent_messages": [c.to_dict() for c in recent_chat],
        }
    )
