import logging
from flask import current_app
from app.extensions import db
from app.models.ball import Ball
from app.models.match import Match
from app.services.groq_client import get_groq_client
from app.services.scoring_service import get_scorecard_data

logger = logging.getLogger(__name__)

INSUFFICIENT_DATA_MSG = "I don't have enough match data to answer that question."


def build_match_context(match: Match) -> str:
    scorecard = get_scorecard_data(match.id, match.current_innings)
    last_ball = (
        Ball.query.filter_by(match_id=match.id, innings=match.current_innings)
        .order_by(Ball.seq.desc())
        .first()
    )
    current_over_idx = match.legal_balls // 6
    prev_over_idx = current_over_idx - 1
    prev_over_runs = None
    if prev_over_idx >= 0:
        prev_balls = Ball.query.filter_by(
            match_id=match.id, innings=match.current_innings, over_number=prev_over_idx
        ).all()
        if prev_balls:
            prev_over_runs = sum((b.runs or 0) + (b.extras or 0) for b in prev_balls)

    lines = [
        f"Match: {match.name} (id={match.id})",
        f"Status: {match.status}",
        f"Teams: {match.team_a} vs {match.team_b}",
        f"Current innings: {match.current_innings}",
        f"Batting team: {match.batting_team}",
        f"Bowling team: {match.bowling_team}",
        f"Current score: {match.total_runs}/{match.wickets}",
        f"Overs: {match.current_over}",
        f"Current run rate: {match.current_run_rate:.2f}",
        f"Total extras: {scorecard['extras']}",
    ]

    if scorecard["batting"]:
        top = scorecard["batting"][0]
        lines.append(f"Top scorer: {top['name']} with {top['runs']} runs ({top['balls']} balls)")
        bat_summary = ", ".join(
            f"{b['name']}: {b['runs']}({b['balls']})" for b in scorecard["batting"][:8]
        )
        lines.append(f"Batting figures: {bat_summary}")
    else:
        lines.append("Batting figures: none yet")

    if scorecard["bowling"]:
        bowl_summary = ", ".join(
            f"{bw['name']}: {bw['wickets']}/{bw['runs']} ({bw['overs']} ov)"
            for bw in scorecard["bowling"][:8]
        )
        lines.append(f"Bowling figures: {bowl_summary}")

    if prev_over_runs is not None:
        lines.append(f"Previous over (over {prev_over_idx}) runs: {prev_over_runs}")

    if last_ball:
        lines.append(
            f"Latest delivery: over {last_ball.over_number}.{last_ball.ball_number}, "
            f"{last_ball.bowler} to {last_ball.batsman}, "
            f"runs={last_ball.runs}, extras={last_ball.extras} ({last_ball.extra_type or 'none'}), "
            f"wicket={last_ball.wicket}"
        )

    return "\n".join(lines)


def answer_match_question(match_id: str, question: str):
    match = db.session.get(Match, match_id)
    if not match:
        return None, "Match not found.", 404

    ball_count = Ball.query.filter_by(match_id=match_id).count()
    if ball_count == 0:
        return INSUFFICIENT_DATA_MSG, None, 200

    api_key = current_app.config.get("GROQ_API_KEY", "")
    model = current_app.config.get("GROQ_MODEL", "llama-3.1-8b-instant")
    timeout = current_app.config.get("GROQ_TIMEOUT_SECONDS", 8.0)

    if not api_key:
        return None, "AI service is unavailable (API key not configured).", 503

    context = build_match_context(match)
    try:
        client = get_groq_client(api_key=api_key, timeout=timeout)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Krikbuzz Live's grounded cricket assistant. "
                        "Answer the user's question strictly using ONLY the verified match facts provided. "
                        "Do not guess, invent, or extrapolate any statistics, player names, or events. "
                        f"If the facts do not contain the answer, reply exactly: {INSUFFICIENT_DATA_MSG}"
                    ),
                },
                {
                    "role": "user",
                    "content": f"Verified match facts:\n{context}\n\nQuestion: {question}",
                },
            ],
            max_tokens=150,
            temperature=0.0,
        )
        answer = (response.choices[0].message.content or "").strip()
        if not answer:
            return INSUFFICIENT_DATA_MSG, None, 200
        return answer, None, 200
    except Exception as exc:
        err_name = type(exc).__name__
        logger.warning("Groq ask-the-match failed: %s: %s", err_name, str(exc)[:200])
        if err_name == "RateLimitError":
            retry_after = ""
            try:
                resp = getattr(exc, "response", None)
                if resp is not None:
                    ra = resp.headers.get("retry-after")
                    if ra and ra.isdigit():
                        mins = max(1, round(int(ra) / 60))
                        retry_after = f" (retry in ~{mins} min)"
            except Exception:
                pass
            return (
                None,
                f"Groq daily/rate limit reached for model {model}{retry_after}. Please try again later.",
                429,
            )
        return None, f"AI service unavailable ({err_name}). Check GROQ_API_KEY and GROQ_MODEL.", 503
