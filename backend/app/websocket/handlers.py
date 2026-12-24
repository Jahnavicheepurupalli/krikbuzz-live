import json
import logging
from flask import request
from app.extensions import db, sock
from app.models.ball import Ball
from app.models.match import Match
from app.services.websocket_service import ws_manager
from app.utils.validators import validate_match_id

logger = logging.getLogger(__name__)


def register_websocket_handlers():
    @sock.route("/ws")
    def match_ws(ws):
        match_id = request.args.get("matchId", "demo").strip()
        since_raw = request.args.get("since", "0")

        if not validate_match_id(match_id):
            ws.send(json.dumps({"type": "error", "error": "Invalid match ID."}))
            return

        match = db.session.get(Match, match_id)
        if not match:
            ws.send(json.dumps({"type": "error", "error": "Match not found."}))
            return

        try:
            since = max(0, int(since_raw))
        except ValueError:
            since = 0

        # Register in replaying mode so any live ball broadcast during DB replay is buffered
        conn = ws_manager.register(match_id, ws)
        try:
            missed_balls = (
                Ball.query.filter(Ball.match_id == match_id, Ball.seq > since)
                .order_by(Ball.seq.asc())
                .all()
            )
            last_replayed_seq = since
            for ball in missed_balls:
                payload = ball.to_ws_payload()
                if conn.send_json(payload):
                    last_replayed_seq = ball.seq
                else:
                    return

            # Atomically switch to live mode and flush buffered balls > last_replayed_seq
            ws_manager.finish_replay(conn, last_replayed_seq)

            # Release SQLite connection/transaction before blocking on ws.receive()
            db.session.remove()

            # Keep connection alive until client disconnects
            while True:
                data = ws.receive()
                if data is None:
                    break
        except Exception as exc:
            logger.debug("WebSocket disconnected for match %s: %s", match_id, type(exc).__name__)
        finally:
            db.session.remove()
            ws_manager.unregister(conn)
