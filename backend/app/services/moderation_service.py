import json
import logging
import re
from flask import current_app
from app.services.groq_client import get_groq_client

logger = logging.getLogger(__name__)

# Explicit fallback filter used ONLY when Groq moderation is temporarily unreachable
_BLOCKED_PATTERNS = re.compile(
    r"\b(kill yourself|rape|terrorist|bomb threat|nigger|faggot)\b",
    re.IGNORECASE,
)


def moderate_message(text: str):
    """
    Returns (allowed: bool, reason: str, status_code: int).
    - Ordinary cricket discussions are explicitly allowed.
    - Abusive/harmful messages return (False, reason, 422).
    - If Groq is unavailable, apply the explicit fallback safety filter so normal
      fan chat keeps working without pretending AI moderation succeeded.
    """
    api_key = current_app.config.get("GROQ_API_KEY", "")
    model = current_app.config.get("GROQ_MODEL", "openai/gpt-oss-20b")
    timeout = current_app.config.get("GROQ_TIMEOUT_SECONDS", 10.0)

    if not api_key:
        if _BLOCKED_PATTERNS.search(text):
            return False, "Message blocked by safety filter.", 422
        return True, "", 200

    try:
        client = get_groq_client(api_key=api_key, timeout=timeout)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a friendly sports fan-chat moderator. "
                        "ALWAYS allow normal cricket discussions, cheering, opinions, and banter. "
                        "Block ONLY clearly abusive, hateful, threatening, sexually explicit, or spam messages. "
                        'Respond ONLY with JSON: {"allowed": true, "reason": ""} '
                        'or {"allowed": false, "reason": "short reason"}.'
                    ),
                },
                {"role": "user", "content": text},
            ],
            max_tokens=60,
            temperature=0.0,
        )
        raw = (response.choices[0].message.content or "").strip()
        if raw.startswith("```"):
            raw = raw.strip("`").replace("json", "", 1).strip()
        parsed = json.loads(raw)
        if not isinstance(parsed, dict) or "allowed" not in parsed:
            raise ValueError("Invalid moderation JSON")
        if parsed["allowed"] is True:
            return True, "", 200
        return False, parsed.get("reason") or "Message rejected by moderation.", 422
    except Exception as exc:
        logger.warning("Groq moderation fallback triggered (%s): %s", type(exc).__name__, str(exc)[:180])
        if _BLOCKED_PATTERNS.search(text):
            return False, "Message blocked by safety filter.", 422
        return True, "", 200
