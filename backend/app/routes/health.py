from flask import Blueprint
from app.utils.responses import success_response

health_bp = Blueprint("health", __name__)


@health_bp.route("/", methods=["GET"])
def index():
    return success_response(
        {
            "service": "Krikbuzz Live API",
            "status": "ok",
            "health": "/api/health",
            "websocket": "/ws?matchId=demo&since=0",
        }
    )


@health_bp.route("/api/health", methods=["GET"])
def health():
    return success_response({"status": "ok"})
