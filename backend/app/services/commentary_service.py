import logging
from app.services.groq_client import get_groq_client

logger = logging.getLogger(__name__)


def _fallback_commentary(ball_data: dict) -> str:
    batsman = ball_data.get("batsman", "Batsman")
    bowler = ball_data.get("bowler", "Bowler")
    runs = ball_data.get("runs", 0)
    extras = ball_data.get("extras", 0)
    extra_type = ball_data.get("extra_type")
    wicket = ball_data.get("wicket", False)
    dismissal = ball_data.get("dismissal_type")

    if wicket:
        return f"OUT! {bowler} dismisses {batsman}" + (f" ({dismissal})." if dismissal else ".")
    if extra_type == "wide":
        return f"Wide ball from {bowler}, {extras} extra run."
    if extra_type == "no-ball":
        return f"No-ball by {bowler}! {runs + extras} added to the total."
    if extra_type in ("bye", "leg-bye"):
        return f"{extras} {extra_type} off {bowler}'s delivery."
    if runs == 6:
        return f"SIX! {batsman} launches {bowler} over the ropes!"
    if runs == 4:
        return f"FOUR! {batsman} drives {bowler} cleanly to the boundary."
    if runs == 0:
        return f"Dot ball. {bowler} keeps it tight to {batsman}."
    return f"{batsman} takes {runs} run{'s' if runs != 1 else ''} off {bowler}."


def generate_commentary_text(ball_data: dict, api_key: str, model: str, timeout: float) -> str:
    if not api_key:
        return _fallback_commentary(ball_data)

    prompt = (
        "Write exactly ONE short, energetic cricket commentary sentence (max 18 words) "
        "using ONLY the delivery facts below. Do not invent player stats or other events.\n"
        f"Over: {ball_data.get('over')}.{ball_data.get('ball')}\n"
        f"Batsman: {ball_data.get('batsman')}\n"
        f"Bowler: {ball_data.get('bowler')}\n"
        f"Runs: {ball_data.get('runs')}\n"
        f"Extras: {ball_data.get('extras')} ({ball_data.get('extra_type') or 'none'})\n"
        f"Wicket: {ball_data.get('wicket')} ({ball_data.get('dismissal_type') or 'none'})"
    )

    try:
        client = get_groq_client(api_key=api_key, timeout=timeout)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a concise live cricket commentator. Use only provided facts.",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=50,
            temperature=0.5,
        )
        text = (response.choices[0].message.content or "").strip()
        return text if text else _fallback_commentary(ball_data)
    except Exception as exc:
        logger.warning("Groq commentary generation failed: %s", type(exc).__name__)
        return _fallback_commentary(ball_data)


def generate_commentary_async(app, ball_id: int, match_id: str, seq: int, ball_data: dict):
    """Run in a background thread so ball broadcasts are never delayed by AI."""
    from app.extensions import db
    from app.models.ball import Ball
    from app.services.websocket_service import ws_manager

    # Only hit Groq for background simulator balls when explicitly enabled;
    # otherwise the 3s loop burns ~20 req/min and causes RateLimitError for Ask AI & Chat.
    ai_enabled = str(app.config.get("AI_COMMENTARY_ENABLED", False)).lower() == "true"
    api_key = app.config.get("GROQ_API_KEY", "") if ai_enabled else ""
    model = app.config.get("GROQ_MODEL", "openai/gpt-oss-20b")
    timeout = app.config.get("GROQ_TIMEOUT_SECONDS", 10.0)

    commentary = generate_commentary_text(ball_data, api_key, model, timeout)
    with app.app_context():
        from app.utils.db_utils import commit_with_retry

        try:
            ball = db.session.get(Ball, ball_id)
            if not ball:
                return
            ball.ai_commentary = commentary
            commit_with_retry(db.session)
        finally:
            db.session.remove()

    ws_manager.broadcast(
        match_id,
        {
            "type": "commentary",
            "matchId": match_id,
            "seq": seq,
            "commentary": commentary,
        },
    )
