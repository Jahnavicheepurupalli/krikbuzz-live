from unittest.mock import patch
from app.extensions import db
from app.models.ball import Ball
from app.models.match import Match
from app.services.prediction_service import calculate_points, score_completed_over
from app.services.scoring_service import format_overs, recompute_match_score
from app.services.websocket_service import WebSocketManager


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_signup_duplicate_and_login(client):
    r1 = client.post(
        "/api/auth/signup",
        json={"name": "Aarav", "email": "aarav@example.com", "password": "password123"},
    )
    assert r1.status_code == 201
    data = r1.get_json()
    assert "token" in data
    assert data["user"]["role"] == "fan"

    # Duplicate email rejected
    r2 = client.post(
        "/api/auth/signup",
        json={"name": "Aarav", "email": "aarav@example.com", "password": "password123"},
    )
    assert r2.status_code == 409

    # Valid login
    r3 = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "password123"},
    )
    assert r3.status_code == 200
    assert "token" in r3.get_json()

    # Invalid password rejected
    r4 = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "wrongpassword"},
    )
    assert r4.status_code == 401


def test_jwt_and_role_enforcement(client, fan_token, admin_token):
    # Missing token -> 401
    assert client.post("/api/matches/demo/simulate").status_code == 401
    # Fan token -> 403
    assert (
        client.post(
            "/api/matches/demo/simulate",
            headers={"Authorization": f"Bearer {fan_token}"},
        ).status_code
        == 403
    )
    # Admin token -> 201
    resp = client.post(
        "/api/matches/demo/simulate",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.get_json()["ball"]["seq"] == 1


def test_matches_and_balls_since_ordering(client, admin_token):
    matches = client.get("/api/matches?includeSimulated=true").get_json()["matches"]
    assert any(m["id"] == "demo" for m in matches)
    normal_matches = client.get("/api/matches").get_json()["matches"]
    assert all(m["id"] != "demo" for m in normal_matches)

    for _ in range(3):
        client.post(
            "/api/matches/demo/simulate",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

    resp = client.get("/api/matches/demo/balls?since=1")
    assert resp.status_code == 200
    balls = resp.get_json()["balls"]
    assert [b["seq"] for b in balls] == [2, 3]


def test_scoring_rules_wides_noballs_overs(app):
    with app.app_context():
        match = db.session.get(Match, "demo")
        # 1 legal run, 1 wide (illegal), 1 no-ball + 4 runs (illegal), 1 legal dot
        balls = [
            Ball(match_id="demo", seq=1, innings=1, over_number=0, ball_number=1, batsman="A", bowler="B", runs=1, extras=0, legal_delivery=True),
            Ball(match_id="demo", seq=2, innings=1, over_number=0, ball_number=2, batsman="A", bowler="B", runs=0, extras=1, extra_type="wide", legal_delivery=False),
            Ball(match_id="demo", seq=3, innings=1, over_number=0, ball_number=2, batsman="A", bowler="B", runs=4, extras=1, extra_type="no-ball", legal_delivery=False),
            Ball(match_id="demo", seq=4, innings=1, over_number=0, ball_number=2, batsman="A", bowler="B", runs=0, extras=0, legal_delivery=True, wicket=True),
        ]
        db.session.add_all(balls)
        db.session.commit()
        recompute_match_score(match)
        assert match.total_runs == 7
        assert match.wickets == 1
        assert match.legal_balls == 2
        assert match.current_over == "0.2"
        assert format_overs(98) == "16.2"


def test_websocket_replay_live_sync():
    class FakeWS:
        def __init__(self):
            self.sent = []

        def send(self, data):
            self.sent.append(data)

    mgr = WebSocketManager()
    ws = FakeWS()
    conn = mgr.register("demo", ws)

    # Broadcast ball 102 and 103 while client is still replaying up to 102
    mgr.broadcast("demo", {"type": "ball", "seq": 102, "matchId": "demo"})
    mgr.broadcast("demo", {"type": "ball", "seq": 103, "matchId": "demo"})
    assert len(ws.sent) == 0

    mgr.finish_replay(conn, last_replayed_seq=102)
    assert len(ws.sent) == 1
    assert '"seq": 103' in ws.sent[0]


def test_predictions_locking_scoring_and_leaderboard(app, client, fan_token):
    headers = {"Authorization": f"Bearer {fan_token}"}

    # Locked for current over 0
    r_locked = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 0, "bucket": "6-10"},
        headers=headers,
    )
    assert r_locked.status_code == 409

    # Valid for upcoming over 1
    r_ok = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "6-10"},
        headers=headers,
    )
    assert r_ok.status_code == 201

    # Duplicate rejected
    r_dup = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "11+"},
        headers=headers,
    )
    assert r_dup.status_code == 409

    # Add over 1 balls totaling 8 runs (bucket 6-10 -> exact 10 pts)
    with app.app_context():
        db.session.add(
            Ball(match_id="demo", seq=10, innings=1, over_number=1, ball_number=1, batsman="A", bowler="B", runs=8, extras=0, legal_delivery=True)
        )
        db.session.commit()
        assert score_completed_over("demo", 1, 1) == 1
        # Idempotent second call scores 0
        assert score_completed_over("demo", 1, 1) == 0

    lb = client.get("/api/matches/demo/leaderboard").get_json()["leaderboard"]
    assert len(lb) == 1
    assert lb[0]["total_points"] == 10
    assert lb[0]["correct_predictions"] == 1
    assert calculate_points("0-5", "6-10") == 3
    assert calculate_points("0-5", "11+") == 0


def test_chat_moderation_and_rate_limit(client, fan_token):
    headers = {"Authorization": f"Bearer {fan_token}"}

    # Moderation rejection -> 422
    with patch("app.routes.chat.moderate_message", return_value=(False, "Abusive content", 422)):
        r_bad = client.post("/api/matches/demo/chat", json={"text": "bad words"}, headers=headers)
        assert r_bad.status_code == 422

    # Normal continuous messages allowed freely; anti-flood kicks in above 30 / 10s
    from app.routes.chat import reset_rate_limits
    reset_rate_limits()
    with patch("app.routes.chat.moderate_message", return_value=(True, "", 200)):
        for i in range(10):
            r = client.post("/api/matches/demo/chat", json={"text": f"Shot {i}!"}, headers=headers)
            assert r.status_code == 201


def test_ask_match_refusal_when_no_data(client):
    resp = client.post("/api/matches/demo/ask", json={"question": "Who is the top scorer?"})
    assert resp.status_code == 200
    assert resp.get_json()["answer"] == "I don't have enough match data to answer that question."


def test_cricket_format_and_category_classification():
    from app.services.cricket_provider import classify_category, classify_format

    assert classify_format("test", "India vs Australia, 1st Test") == "test"
    assert classify_format("odi", "ICC Champions Trophy Final") == "odi"
    assert classify_format("t20", "India vs England, 2nd T20I") == "t20"
    assert classify_format("t10", "Abu Dhabi T10") == "t10"
    assert classify_category("ICC T20 World Cup Final", ["India", "South Africa"], "t20") == "international"
    assert classify_category("IPL 2026 - CSK vs MI", ["Chennai Super Kings", "Mumbai Indians"], "t20") == "domestic"
    assert classify_category("WPL - RCB Women vs MI Women", ["RCB Women", "MI Women"], "t20") == "domestic"
