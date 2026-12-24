import json
import threading
from collections import defaultdict


class ClientConnection:
    def __init__(self, ws, match_id: str):
        self.ws = ws
        self.match_id = match_id
        self.last_seq = 0
        self.replaying = True
        self.buffer = []
        self.lock = threading.Lock()
        self.closed = False

    def send_json(self, payload: dict) -> bool:
        if self.closed:
            return False
        try:
            self.ws.send(json.dumps(payload))
            return True
        except Exception:
            self.closed = True
            return False


class WebSocketManager:
    """Thread-safe per-match WebSocket registry with replay/live synchronization."""

    def __init__(self):
        self._lock = threading.RLock()
        self._clients = defaultdict(set)

    def register(self, match_id: str, ws) -> ClientConnection:
        conn = ClientConnection(ws, match_id)
        with self._lock:
            self._clients[match_id].add(conn)
        return conn

    def unregister(self, conn: ClientConnection):
        conn.closed = True
        with self._lock:
            clients = self._clients.get(conn.match_id)
            if clients:
                clients.discard(conn)
                if not clients:
                    self._clients.pop(conn.match_id, None)

    def count(self, match_id: str = None) -> int:
        with self._lock:
            if match_id is not None:
                return len(self._clients.get(match_id, set()))
            return sum(len(s) for s in self._clients.values())

    def finish_replay(self, conn: ClientConnection, last_replayed_seq: int):
        """Atomically flush buffered live ball events strictly greater than last_replayed_seq."""
        with conn.lock:
            conn.last_seq = max(conn.last_seq, last_replayed_seq)
            conn.replaying = False
            pending = list(conn.buffer)
            conn.buffer.clear()

        for payload in pending:
            if payload.get("type") == "ball":
                seq = payload.get("seq", 0)
                if seq <= conn.last_seq:
                    continue
                if conn.send_json(payload):
                    conn.last_seq = seq
            else:
                conn.send_json(payload)

    def broadcast(self, match_id: str, payload: dict):
        with self._lock:
            clients = list(self._clients.get(match_id, set()))

        dead = []
        is_ball = payload.get("type") == "ball"
        seq = payload.get("seq", 0) if is_ball else 0

        for conn in clients:
            if conn.closed:
                dead.append(conn)
                continue
            with conn.lock:
                if conn.replaying:
                    conn.buffer.append(payload)
                    continue
                if is_ball and seq <= conn.last_seq:
                    continue
                ok = conn.send_json(payload)
                if ok and is_ball:
                    conn.last_seq = seq
                elif not ok:
                    dead.append(conn)

        for conn in dead:
            self.unregister(conn)


ws_manager = WebSocketManager()
