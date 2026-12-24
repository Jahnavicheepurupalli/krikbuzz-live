import logging
import os
import re
import threading
import time
import httpx

logger = logging.getLogger(__name__)

_cache_lock = threading.Lock()
_cache = {}
CACHE_TTL_SECONDS = int(os.getenv("CRICKET_CACHE_TTL_SECONDS", "300"))
MAX_PAGES = int(os.getenv("CRICKET_MAX_PAGES", "3"))

_INTL_TEAMS = {
    "india", "australia", "england", "south africa", "new zealand", "pakistan",
    "sri lanka", "bangladesh", "west indies", "afghanistan", "zimbabwe",
    "ireland", "scotland", "netherlands", "namibia", "nepal", "oman",
    "uae", "united arab emirates", "usa", "united states", "canada",
    "papua new guinea", "hong kong", "kenya", "uganda", "jersey", "bermuda",
}

_INTL_KEYWORDS = re.compile(
    r"\b(icc|world cup|champions trophy|world test championship|wtc|asia cup|"
    r"t20i|odi|test series|women's world cup|u19 world cup|tri-series)\b",
    re.IGNORECASE,
)

_DOMESTIC_KEYWORDS = re.compile(
    r"\b(ipl|indian premier league|wpl|women's premier league|bbl|big bash|"
    r"psl|cpl|sa20|ilt20|bpl|lpl|mlc|hundred|vitality blast|ranji|vijay hazare|"
    r"syed mushtaq|sheffield shield|county championship|super smash|t10)\b",
    re.IGNORECASE,
)


def get_provider_config():
    return {
        "provider": os.getenv("CRICKET_PROVIDER", "").strip().lower(),
        "api_key": os.getenv("CRICKET_API_KEY", "").strip(),
        "base_url": os.getenv("CRICKET_API_BASE_URL", "https://api.cricapi.com/v1").rstrip("/"),
    }


def _cache_get(key: str):
    with _cache_lock:
        entry = _cache.get(key)
        if not entry:
            return None
        ts, data = entry
        if time.monotonic() - ts > CACHE_TTL_SECONDS:
            _cache.pop(key, None)
            return None
        return data


def _cache_set(key: str, data):
    with _cache_lock:
        _cache[key] = (time.monotonic(), data)


def classify_format(match_type: str, name: str = "") -> str:
    mt = (match_type or "").strip().lower()
    nm = (name or "").strip().lower()
    if mt in ("test", "tests") or "test" in mt:
        return "test"
    if mt == "odi" or "odi" in mt:
        return "odi"
    if mt in ("t20", "t20i") or "t20" in mt:
        return "t20"
    if mt == "t10" or "t10" in mt or "t10" in nm:
        return "t10"
    if "odi" in nm:
        return "odi"
    if "t20" in nm:
        return "t20"
    if "test" in nm:
        return "test"
    return "other"


def classify_category(name: str, teams: list, match_type: str = "") -> str:
    nm = name or ""
    if _DOMESTIC_KEYWORDS.search(nm):
        return "domestic"
    if _INTL_KEYWORDS.search(nm):
        return "international"
    clean_teams = {re.sub(r"\s+(women|u19|a)$", "", str(t).strip().lower()) for t in (teams or [])}
    if len(clean_teams) >= 2 and clean_teams.issubset(_INTL_TEAMS):
        return "international"
    return "domestic"


def _normalize_match(item: dict) -> dict:
    name = item.get("name") or ""
    match_type = item.get("matchType") or ""
    teams = item.get("teams") or []
    fmt = classify_format(match_type, name)
    category = classify_category(name, teams, match_type)
    return {
        "id": item.get("id"),
        "name": name,
        "match_type": match_type,
        "format": fmt,
        "category": category,
        "status": item.get("status"),
        "venue": item.get("venue"),
        "date": item.get("date"),
        "date_time_gmt": item.get("dateTimeGMT"),
        "teams": teams,
        "team_info": item.get("teamInfo", []),
        "score": item.get("score", []),
        "match_started": bool(item.get("matchStarted")),
        "match_ended": bool(item.get("matchEnded")),
        "series_id": item.get("series_id"),
        "source": "provider",
    }


def _request_cricapi(endpoint: str, params: dict = None):
    cfg = get_provider_config()
    if not cfg["provider"] or not cfg["api_key"]:
        return None, "unconfigured", "Set CRICKET_PROVIDER and CRICKET_API_KEY in backend/.env."

    if cfg["provider"] not in ("cricapi", "cricketdata"):
        return None, "unavailable", f"Unsupported CRICKET_PROVIDER: {cfg['provider']}"

    query = {"apikey": cfg["api_key"]}
    if params:
        query.update(params)

    url = f"{cfg['base_url']}/{endpoint}"
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, params=query)
            resp.raise_for_status()
            payload = resp.json()
        if payload.get("status") != "success":
            reason = payload.get("reason") or "CricketData API returned an unsuccessful status."
            return None, "unavailable", reason
        return payload.get("data"), "ok", None
    except httpx.TimeoutException:
        logger.warning("CricketData API timeout on %s", endpoint)
        return None, "unavailable", "CricketData API request timed out."
    except httpx.HTTPStatusError as exc:
        logger.warning("CricketData API HTTP %s on %s", exc.response.status_code, endpoint)
        return None, "unavailable", f"CricketData API returned HTTP {exc.response.status_code}."
    except Exception as exc:
        logger.warning("CricketData API error on %s: %s", endpoint, type(exc).__name__)
        return None, "unavailable", "Unable to reach CricketData API."


def _fetch_all_combined():
    """
    Merge `currentMatches` and `matches` (with bounded pagination) and deduplicate by ID.
    This ensures ICC, Test, ODI, T20, T10, IPL, and domestic leagues are all captured
    rather than only the first page of ODI/current matches.
    """
    cache_key = "combinedMatches"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached, "ok", None

    by_id = {}
    last_state = "ok"
    last_err = None

    for endpoint, pages in (("currentMatches", max(1, MAX_PAGES)), ("matches", 1)):
        for page in range(pages):
            data, state, err = _request_cricapi(endpoint, {"offset": page * 25})
            if state != "ok":
                last_state = state
                last_err = err
                break
            rows = data or []
            for item in rows:
                mid = item.get("id")
                if not mid:
                    continue
                norm = _normalize_match(item)
                # Prefer entries that include live score data
                if mid not in by_id or (not by_id[mid].get("score") and norm.get("score")):
                    by_id[mid] = norm
            if len(rows) < 25:
                break

    if not by_id and last_state != "ok":
        return [], last_state, last_err

    combined = list(by_id.values())
    _cache_set(cache_key, combined)
    return combined, "ok", None


def _apply_filters(matches: list, fmt: str = "all", category: str = "all") -> list:
    result = matches
    if fmt and fmt != "all":
        result = [m for m in result if m.get("format") == fmt]
    if category and category != "all":
        result = [m for m in result if m.get("category") == category]
    return result


def _count_formats(matches: list) -> dict:
    counts = {"all": len(matches), "test": 0, "odi": 0, "t20": 0, "t10": 0, "other": 0}
    for m in matches:
        f = m.get("format", "other")
        counts[f] = counts.get(f, 0) + 1
    return counts


def fetch_current_matches(filter_kind: str = "live", fmt: str = "all", category: str = "all"):
    raw, state, err = _fetch_all_combined()
    if state != "ok":
        return {
            "source": "provider",
            "status": state,
            "message": err,
            "matches": [],
            "formats": {},
        }

    if filter_kind == "live":
        subset = [m for m in raw if m["match_started"] and not m["match_ended"]]
        status_label = "live"
    elif filter_kind == "upcoming":
        subset = [m for m in raw if not m["match_started"] and not m["match_ended"]]
        status_label = "upcoming"
    elif filter_kind == "completed":
        subset = [m for m in raw if m["match_ended"]]
        status_label = "completed"
    else:
        subset = raw
        status_label = "all"

    filtered = _apply_filters(subset, fmt, category)
    return {
        "source": "provider",
        "status": status_label,
        "cached": True,
        "matches": filtered,
        "formats": _count_formats(subset),
    }


def fetch_live_matches(fmt: str = "all", category: str = "all"):
    return fetch_current_matches("live", fmt=fmt, category=category)


def fetch_schedule(fmt: str = "all", category: str = "all"):
    raw, state, err = _fetch_all_combined()
    if state != "ok":
        return {
            "source": "provider",
            "status": state,
            "message": err,
            "live": [],
            "upcoming": [],
            "completed": [],
            "matches": [],
            "formats": {},
        }

    filtered = _apply_filters(raw, fmt, category)

    def sort_key(m):
        return m.get("date_time_gmt") or m.get("date") or "9999-99-99"

    live = sorted([m for m in filtered if m["match_started"] and not m["match_ended"]], key=sort_key)
    upcoming = sorted([m for m in filtered if not m["match_started"] and not m["match_ended"]], key=sort_key)
    completed = sorted([m for m in filtered if m["match_ended"]], key=sort_key, reverse=True)

    return {
        "source": "provider",
        "status": "ok",
        "cached": True,
        "live": live,
        "upcoming": upcoming,
        "completed": completed,
        "matches": filtered,
        "formats": _count_formats(raw),
    }


def fetch_match_info(match_id: str):
    cache_key = f"match_info:{match_id}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached, "ok", None

    combined = _cache_get("combinedMatches")
    if combined:
        for m in combined:
            if m.get("id") == match_id:
                _cache_set(cache_key, m)
                return m, "ok", None

    data, state, err = _request_cricapi("match_info", {"id": match_id})
    if state != "ok" or not data:
        return None, state, err or "Match not found."

    normalized = _normalize_match(data)
    _cache_set(cache_key, normalized)
    return normalized, "ok", None


def fetch_series(offset: int = 0):
    """Fetch official series & ICC tournaments from CricketData.org /series endpoint (cached)."""
    cache_key = f"series:{offset}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    data, state, err = _request_cricapi("series", {"offset": offset})
    if state != "ok":
        return {"source": "provider", "status": state, "message": err, "series": []}

    series_list = []
    for item in data or []:
        name = item.get("name") or ""
        series_list.append(
            {
                "id": item.get("id"),
                "name": name,
                "start_date": item.get("startDate"),
                "end_date": item.get("endDate"),
                "odi": int(item.get("odi") or 0),
                "t20": int(item.get("t20") or 0),
                "test": int(item.get("test") or 0),
                "matches": int(item.get("matches") or 0),
                "is_icc": bool(re.search(r"\bicc\b|world cup|champions trophy|wtc", name, re.IGNORECASE)),
            }
        )

    result = {"source": "provider", "status": "ok", "cached": True, "series": series_list}
    _cache_set(cache_key, result)
    return result


def fetch_series_info(series_id: str):
    """Fetch all real fixtures belonging to a specific series/ICC tournament (cached 10 min)."""
    cache_key = f"series_info:{series_id}"
    with _cache_lock:
        entry = _cache.get(cache_key)
        if entry and (time.monotonic() - entry[0] <= max(CACHE_TTL_SECONDS, 600)):
            return entry[1]

    data, state, err = _request_cricapi("series_info", {"id": series_id})
    if state != "ok" or not data:
        return {"source": "provider", "status": state, "message": err or "Series not found.", "info": {}, "matches": []}

    raw_list = data.get("matchList") or []
    matches = sorted(
        [_normalize_match(m) for m in raw_list if m.get("id")],
        key=lambda m: m.get("date_time_gmt") or m.get("date") or "9999-99-99",
    )
    result = {
        "source": "provider",
        "status": "ok",
        "cached": True,
        "info": data.get("info") or {},
        "matches": matches,
    }
    _cache_set(cache_key, result)
    return result


def fetch_match_scorecard(match_id: str):
    """Fetch provider match scorecard when supported by subscription (cached)."""
    cache_key = f"scorecard:{match_id}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached, "ok", None

    data, state, err = _request_cricapi("match_scorecard", {"id": match_id})
    if state != "ok" or not data:
        return None, state, err or "Scorecard unavailable for this match on the current plan."

    _cache_set(cache_key, data)
    return data, "ok", None
