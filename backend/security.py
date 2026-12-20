import time
from collections import defaultdict
from typing import Dict, List, Optional
from fastapi import Header, HTTPException, Request
import database as db

_GUEST_RATE_BUCKETS: Dict[str, List[float]] = defaultdict(list)
GUEST_MAX_REQUESTS_PER_MINUTE = 10


def enforce_guest_rate_limit(request: Request, is_authenticated: bool) -> None:
    if is_authenticated:
        return
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 60.0
    recent = [ts for ts in _GUEST_RATE_BUCKETS[client_ip] if ts > window_start]
    if len(recent) >= GUEST_MAX_REQUESTS_PER_MINUTE:
        raise HTTPException(
            status_code=429,
            detail="Guest rate limit exceeded. Please sign in for unlimited usage.",
        )
    recent.append(now)
    _GUEST_RATE_BUCKETS[client_ip] = recent


def extract_bearer_token(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header.")
    return authorization.split(" ", 1)[1].strip()


def get_current_user(authorization: Optional[str] = Header(default=None)):
    token = extract_bearer_token(authorization)
    user = db.get_user_by_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    return user


def get_optional_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    return db.get_user_by_token(token)
