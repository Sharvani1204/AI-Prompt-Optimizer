import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import requests
import streamlit as st

DEFAULT_BASE_URL = os.environ.get("PROMPTOPT_API_URL", "http://localhost:8000")
USE_MOCKS = os.environ.get("USE_MOCKS", "false").lower() in ("1", "true", "yes")
TIMEOUT = 120

LLM_OPTIONS = ["OpenAI", "Gemini", "Claude", "Llama"]
MODEL_NAME_MAP = {
    "GPT": "gpt-4o",
    "Gemini": "gemini-3.5-flash-lite",
    "Claude": "claude-sonnet-4-20250514",
    "Llama": "openai/gpt-oss-20b",
}
PROVIDER_ENV_MAP = {
    "OpenAI": "OPENAI_API_KEY",
    "GPT": "OPENAI_API_KEY",
    "Gemini": "GEMINI_API_KEY",
    "Claude": "ANTHROPIC_API_KEY",
    "Llama": "GROQ_API_KEY",
}
PROVIDER_KEY_MAP = {
    "OpenAI": "openai",
    "GPT": "openai",
    "Gemini": "gemini",
    "Claude": "anthropic",
    "Llama": "groq",
}


def get_session_llm_key(llm_label: str) -> Optional[str]:
    key_name = PROVIDER_KEY_MAP.get(llm_label, (llm_label or "").lower())
    try:
        val = st.session_state.get("session_api_keys", {}).get(key_name, "")
        return val.strip() if val and val.strip() else None
    except Exception:
        return None


def resolve_model_name(llm_label: str) -> str:
    return MODEL_NAME_MAP.get(llm_label, llm_label)


def friendly_llm_name(model_name: str) -> str:
    if not model_name:
        return "Unspecified"
    low = model_name.lower()
    if "gpt" in low:
        return "OpenAI"
    if "gemini" in low:
        return "Gemini"
    if "claude" in low:
        return "Claude"
    if "llama" in low:
        return "Llama"
    return model_name


def get_base_url() -> str:
    try:
        url = st.session_state.get("settings", {}).get("api_base_url", DEFAULT_BASE_URL)
        return (url or DEFAULT_BASE_URL).rstrip("/")
    except Exception:
        return DEFAULT_BASE_URL.rstrip("/")


@st.cache_resource
def get_http_session() -> requests.Session:
    return requests.Session()


class APIClientError(Exception):
    """Raised when a backend API call fails."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


def _request(method: str, endpoint: str, **kwargs: Any) -> Any:
    base_url = get_base_url()
    url = f"{base_url}{endpoint}"
    headers = dict(kwargs.pop("headers", {}) or {})
    try:
        token = st.session_state.get("auth_token")
    except Exception:
        token = None
    if token and "Authorization" not in headers:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = get_http_session().request(method, url, headers=headers, timeout=TIMEOUT, **kwargs)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError as exc:
        raise APIClientError("Unable to connect to the server. Please try again.") from exc
    except requests.exceptions.Timeout as exc:
        raise APIClientError("The request timed out. Please try again.") from exc
    except requests.exceptions.HTTPError as exc:
        message = "Something went wrong. Please try again in a moment."
        if exc.response is not None:
            try:
                err_body = exc.response.json()
                detail = err_body.get("detail") if isinstance(err_body, dict) else None
                if isinstance(detail, str) and detail.strip():
                    message = detail.strip()
                elif isinstance(detail, list) and detail:
                    first_msg = detail[0].get("msg") if isinstance(detail[0], dict) else None
                    if isinstance(first_msg, str) and first_msg.strip():
                        message = first_msg.strip()
            except ValueError:
                pass
        raise APIClientError(message, status_code=exc.response.status_code if exc.response is not None else None) from exc


def raw_request(
    method: str,
    endpoint: str,
    payload: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
) -> Tuple[Optional[int], float, Any, Optional[str]]:
    """Execute a raw HTTP request for the API Console without raising on HTTP error statuses."""
    base_url = get_base_url()
    url = f"{base_url}{endpoint}"
    t0 = time.perf_counter()
    try:
        resp = get_http_session().request(
            method,
            url,
            json=payload if method.upper() != "GET" else None,
            params=params,
            timeout=TIMEOUT,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        try:
            body: Any = resp.json()
        except ValueError:
            body = resp.text
        return resp.status_code, elapsed_ms, body, None
    except requests.exceptions.RequestException as exc:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return None, elapsed_ms, None, str(exc)


def check_health() -> Dict[str, Any]:
    """GET /health -> FastAPI service and module status."""
    if USE_MOCKS:
        return {
            "status": "mock",
            "service": "PromptOpt API (Mock Mode)",
            "version": "1.0.0",
            "member_modules": {"member1": "mock", "member2": "mock", "member3": "mock"},
        }
    return _request("GET", "/health")


@st.cache_data(ttl=5, show_spinner=False)
def is_backend_online(base_url: str) -> bool:
    """Check GET /api/health (with /health fallback), cached for 5 seconds."""
    if USE_MOCKS:
        return True
    url_base = base_url.rstrip("/")
    for path in ("/api/health", "/health"):
        try:
            resp = get_http_session().get(f"{url_base}{path}", timeout=2)
            if resp.status_code == 200:
                return True
        except requests.exceptions.RequestException:
            return False
    return False


@st.cache_data(ttl=10, show_spinner=False)
def get_provider_status(base_url: str) -> Dict[str, bool]:
    """Fetch boolean provider key status from GET /health (never exposes keys)."""
    if USE_MOCKS:
        return {"openai": False, "gemini": False, "anthropic": False, "groq": False}
    try:
        resp = get_http_session().get(f"{base_url.rstrip('/')}/health", timeout=3)
        if resp.status_code == 200:
            return resp.json().get("providers") or {}
    except requests.exceptions.RequestException:
        pass
    return {}


def format_prompt_id(prompt_id: Optional[int]) -> str:
    """Format a database prompt ID as PO-000001 (or 'Session only' for unsaved guest runs)."""
    if prompt_id is None:
        return "Session only"
    try:
        return f"PO-{int(prompt_id):06d}"
    except (TypeError, ValueError):
        return "Session only"


def analyze_prompt(prompt: str, prompt_name: Optional[str] = None) -> Dict[str, Any]:
    """POST /analyze -> metrics (0-1), overall_score (0-100), grade, weaknesses."""
    if USE_MOCKS:
        return {
            "prompt_id": 1,
            "prompt": prompt,
            "overall_score": 58.0,
            "grade": "Weak",
            "metrics": {
                "clarity": 0.72,
                "context": 0.44,
                "specificity": 0.55,
                "intent": 0.80,
                "constraints": 0.38,
                "output_format": 0.42,
                "examples": 0.30,
            },
            "weaknesses": [
                "No output format specified: Define the desired output structure.",
                "No constraints specified: Set limits or boundaries.",
                "No examples provided: Use few-shot examples.",
            ],
        }
    payload: Dict[str, Any] = {"prompt": prompt}
    if prompt_name and prompt_name.strip():
        payload["prompt_name"] = prompt_name.strip()
    return _request("POST", "/analyze", json=payload)


def optimize_prompt(
    prompt: str,
    prompt_id: Optional[int] = None,
    quality_threshold: float = 70.0,
    max_iterations: int = 10,
    model_name: str = "gpt-4o",
    task: str = "General",
) -> Dict[str, Any]:
    """POST /optimize -> Bayesian search + gradient-inspired refinement."""
    if USE_MOCKS:
        return {
            "prompt_id": prompt_id or 1,
            "original_prompt": prompt,
            "original_score": 58.0,
            "optimized_prompt": (
                f"{prompt.strip()}\n"
                "[Context: Provide sufficient background information.]\n"
                "[Constraints: Keep the response concise and factual.]\n"
                "[Format: Structure the output using clear headings and bullet points.]"
            ),
            "optimized_score": 84.5,
            "prompting_technique": "Zero-Shot",
            "iterations": 4,
            "candidates_tested": 4,
            "optimization_history": [
                {"iteration": 1, "index": 0, "score": 58.0},
                {"iteration": 2, "index": 1, "score": 68.5},
                {"iteration": 3, "index": 2, "score": 76.0},
                {"iteration": 4, "index": 3, "score": 84.5},
            ],
            "improved": True,
        }
    payload: Dict[str, Any] = {
        "prompt": prompt,
        "provider": (model_name or "gemini").lower(),
        "model_name": resolve_model_name(model_name),
        "task": task,
        "quality_threshold": float(quality_threshold),
        "max_iterations": int(max_iterations),
    }
    if prompt_id is not None:
        payload["prompt_id"] = int(prompt_id)
    session_key = get_session_llm_key(model_name)
    headers = {"X-LLM-API-Key": session_key} if session_key else None
    return _request("POST", "/optimize", json=payload, headers=headers)


def generate_response(
    prompt: str,
    model_name: str = "gpt-4o",
    is_optimized: bool = False,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """POST /generate -> LLM response with measured client latency."""
    resolved_model = resolve_model_name(model_name)
    if USE_MOCKS:
        return {
            "model_name": resolved_model,
            "is_optimized": is_optimized,
            "response_text": f"[Mock {resolved_model}] Sample output for: {prompt[:80]}",
            "latency_s": 0.05,
        }
    payload: Dict[str, Any] = {
        "prompt": prompt,
        "model_name": resolved_model,
        "is_optimized": bool(is_optimized),
    }
    t0 = time.perf_counter()
    session_key = api_key or get_session_llm_key(model_name)
    headers = {"X-LLM-API-Key": session_key} if session_key else None
    data = _request("POST", "/generate", json=payload, headers=headers)
    data["latency_s"] = round(time.perf_counter() - t0, 3)
    return data


def evaluate_responses(
    original_response: str,
    optimized_response: str,
    model_name: str = "gpt-4o",
    prompt_id: Optional[int] = None,
    original_prompt: Optional[str] = None,
) -> Dict[str, Any]:
    """POST /evaluate -> Member 1 semantic similarity + structural comparison."""
    resolved_model = resolve_model_name(model_name)
    if USE_MOCKS:
        return {
            "prompt_id": prompt_id,
            "model_name": resolved_model,
            "metrics": {
                "relevance": 0.88,
                "accuracy": 0.85,
                "completeness": 0.82,
                "coherence": 0.84,
                "helpfulness": 0.85,
                "semantic_similarity": 0.76,
            },
            "overall_score": 84,
            "improvement": 14.5,
            "better_response": "optimized",
        }
    payload: Dict[str, Any] = {
        "model_name": resolved_model,
        "original_response": original_response,
        "optimized_response": optimized_response,
    }
    if prompt_id is not None:
        payload["prompt_id"] = int(prompt_id)
    if original_prompt and original_prompt.strip():
        payload["original_prompt"] = original_prompt.strip()
    return _request("POST", "/evaluate", json=payload)


def submit_feedback(
    rating: int,
    comments: str = "",
    prompt_id: Optional[int] = None,
) -> Dict[str, Any]:
    """POST /feedback -> store rating + comments in SQLite."""
    if USE_MOCKS:
        return {
            "id": 1,
            "prompt_id": prompt_id,
            "rating": rating,
            "comments": comments,
            "status": "feedback_recorded",
        }
    payload: Dict[str, Any] = {"rating": int(rating), "comments": comments or ""}
    if prompt_id is not None:
        payload["prompt_id"] = int(prompt_id)
    return _request("POST", "/feedback", json=payload)


def get_history(limit: int = 50) -> List[Dict[str, Any]]:
    """GET /history -> list of prompt records with nested optimizations, responses, feedbacks."""
    if USE_MOCKS:
        return []
    data = _request("GET", "/history", params={"limit": int(limit)})
    if isinstance(data, dict):
        return data.get("history", [])
    if isinstance(data, list):
        return data
    return []


def register_user(full_name: str, email: str, password: str) -> Dict[str, Any]:
    """POST /auth/register -> create a new user account."""
    if USE_MOCKS:
        return {"id": 1, "full_name": full_name, "email": email}
    return _request(
        "POST",
        "/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )


def login_user(email: str, password: str) -> Dict[str, Any]:
    """POST /auth/login -> authenticate user and return {user, token}."""
    if USE_MOCKS:
        return {"user": {"id": 1, "full_name": "Demo User", "email": email}, "token": "mock-token"}
    return _request("POST", "/auth/login", json={"email": email, "password": password})


def logout_user(token: Optional[str]) -> Dict[str, Any]:
    """POST /auth/logout -> invalidate session token."""
    if USE_MOCKS or not token:
        return {"status": "logged_out"}
    return _request("POST", "/auth/logout", headers={"Authorization": f"Bearer {token}"})


def get_current_user(token: str) -> Dict[str, Any]:
    """GET /auth/me -> validate session token and return user profile."""
    if USE_MOCKS:
        return {"id": 1, "full_name": "Demo User", "email": "demo@promptopt.ai", "created_at": "2026-01-01T00:00:00"}
    return _request("GET", "/auth/me", headers={"Authorization": f"Bearer {token}"})


def update_profile(token: str, full_name: str) -> Dict[str, Any]:
    """PATCH /auth/profile -> update authenticated user's full name."""
    if USE_MOCKS:
        return {"id": 1, "full_name": full_name, "email": "demo@promptopt.ai", "created_at": "2026-01-01T00:00:00"}
    return _request(
        "PATCH",
        "/auth/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": full_name},
    )


def change_password(token: str, current_password: str, new_password: str) -> Dict[str, Any]:
    """POST /auth/change-password -> update authenticated user's password."""
    if USE_MOCKS:
        return {"status": "password_updated"}
    return _request(
        "POST",
        "/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": current_password, "new_password": new_password},
    )


def check_db_status() -> Dict[str, Any]:
    """Safely inspect local SQLite database connectivity and table counts without exposing secrets."""
    root_dir = Path(__file__).resolve().parent.parent
    db_path = Path(os.environ.get("PROMPTOPT_DB_PATH", str(root_dir / "promptopt.db")))
    result: Dict[str, Any] = {
        "path": str(db_path),
        "exists": db_path.exists(),
        "connected": False,
        "counts": {},
        "error": None,
    }
    if not db_path.exists():
        result["error"] = "Database file not found yet (will be created on first API write)."
        return result
    try:
        with sqlite3.connect(str(db_path), timeout=3.0) as conn:
            cur = conn.cursor()
            tables = [
                row[0]
                for row in cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
            for tbl in ("prompts", "optimized_prompts", "responses", "feedbacks"):
                if tbl in tables:
                    cnt = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                    result["counts"][tbl] = int(cnt)
            result["connected"] = True
    except Exception as exc:
        result["error"] = str(exc)
    return result


def delete_history_records(prompt_ids: List[int]) -> int:
    """DELETE /history/{prompt_id} -> permanently remove selected records."""
    deleted = 0
    for pid in prompt_ids:
        _request("DELETE", f"/history/{int(pid)}")
        deleted += 1
    if hasattr(get_history, "clear"):
        get_history.clear()
    return deleted


def get_saved_api_keys_detail() -> Dict[str, Dict[str, Any]]:
    """GET /users/api-keys -> {provider: {configured: bool, masked_key: str|None}}."""
    empty = {p: {"configured": False, "masked_key": None} for p in ("openai", "gemini", "anthropic", "groq")}
    if USE_MOCKS:
        return empty
    try:
        if not st.session_state.get("authenticated") or not st.session_state.get("auth_token"):
            return empty
    except Exception:
        return empty
    data = _request("GET", "/users/api-keys")
    if not isinstance(data, dict):
        return empty
    out: Dict[str, Dict[str, Any]] = {}
    for p in ("openai", "gemini", "anthropic", "groq"):
        val = data.get(p)
        if isinstance(val, dict):
            out[p] = {
                "configured": bool(val.get("configured", False)),
                "masked_key": val.get("masked_key"),
                "is_verified": bool(val.get("is_verified", False)),
                "verified_at": val.get("verified_at"),
            }
        else:
            out[p] = {
                "configured": bool(val),
                "masked_key": None,
                "is_verified": False,
                "verified_at": None,
            }
    return out


def get_saved_api_keys() -> Dict[str, bool]:
    """GET /users/api-keys -> boolean map of providers saved encrypted on the signed-in account."""
    detail = get_saved_api_keys_detail()
    return {k: bool(v.get("configured", False)) for k, v in detail.items()}


def save_user_api_key(provider: str, api_key: str) -> Dict[str, Any]:
    """PUT /users/api-keys/{provider} -> encrypt and save API key on signed-in account."""
    p = (provider or "").strip().lower()
    if USE_MOCKS:
        return {"provider": p, "saved": True}
    return _request("PUT", f"/users/api-keys/{p}", json={"api_key": api_key.strip()})


def delete_user_api_key(provider: str) -> Dict[str, Any]:
    """DELETE /users/api-keys/{provider} -> remove saved API key from signed-in account."""
    p = (provider or "").strip().lower()
    if USE_MOCKS:
        return {"provider": p, "deleted": True}
    return _request("DELETE", f"/users/api-keys/{p}")


def reveal_user_api_key(provider: str) -> Optional[str]:
    """POST /users/api-keys/{provider}/reveal -> decrypt user's own key on explicit click."""
    p = (provider or "").strip().lower()
    if USE_MOCKS:
        return None
    data = _request("POST", f"/users/api-keys/{p}/reveal")
    return data.get("api_key") if isinstance(data, dict) else None


def test_user_api_key(provider: str, api_key: Optional[str] = None) -> Dict[str, Any]:
    """POST /users/api-keys/{provider}/test -> lightweight authenticated provider validation."""
    p = (provider or "").strip().lower()
    if USE_MOCKS:
        return {"provider": p, "status": "CONNECTED", "message": "Connection verified successfully."}
    payload: Dict[str, Any] = {}
    if api_key and api_key.strip():
        payload["api_key"] = api_key.strip()
    return _request("POST", f"/users/api-keys/{p}/test", json=payload)