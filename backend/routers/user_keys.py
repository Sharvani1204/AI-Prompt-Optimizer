"""Authenticated endpoints for per-user encrypted BYOK API key storage."""

import logging
from typing import Any, Dict, Optional
import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import database as db
from backend.crypto import decrypt_secret, encrypt_secret
from backend.providers import get_provider
from backend.security import get_current_user

logger = logging.getLogger("PromptOpt.UserKeys")
router = APIRouter(prefix="/users/api-keys", tags=["User API Keys"])

PROVIDER_DEFAULT_MODELS: Dict[str, str] = {
    "openai": "gpt-4o",
    "gemini": "gemini-3.5-flash-lite",
    "anthropic": "claude-3.5-sonnet",
    "groq": "llama-3.1-8b-instant",
}

PROVIDER_SUPPORTED_MODELS: Dict[str, list[str]] = {
    "openai": ["gpt-4o", "gpt-4o-mini"],
    "gemini": ["gemini-3.5-flash-lite", "gemini-1.5-pro", "gemini-1.5-flash"],
    "anthropic": ["claude-3.5-sonnet", "claude-3-haiku-20240307"],
    "groq": ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"],
}


def _sanitize_provider_error(raw_error: str) -> str:
    """Convert raw provider error messages into safe, concise status text without leaking secrets."""
    low = (raw_error or "").lower()
    if "401" in low or "unauthorized" in low or "invalid api key" in low or "api_key_invalid" in low:
        return "401 Unauthorized (invalid API key). Please check your credentials."
    if "403" in low or "permission" in low or "forbidden" in low:
        return "403 Forbidden (insufficient permissions for this API key)."
    if "402" in low or "429" in low or "quota" in low or "rate limit" in low or "billing" in low:
        return "402/429 (quota, billing, or rate limit reached)."
    if "404" in low or "not found" in low:
        return "404 (endpoint or model not found)."
    if any(k in low for k in ("timeout", "connection", "network", "unreachable")):
        return "Unable to reach the provider. Please try again."
    return "Unable to validate connection with the provider. Please try again."


def _mask_key(plaintext: str) -> str:
    """Safely mask a decrypted API key for display (never logs or exposes full key)."""
    if not plaintext:
        return ""
    if len(plaintext) <= 8:
        return plaintext[:1] + "••••••" + plaintext[-1:] if len(plaintext) > 2 else "••••••••"
    return f"{plaintext[:4]}••••••••{plaintext[-4:]}"


class SaveApiKeyRequest(BaseModel):
    api_key: str = Field(..., min_length=1, description="Provider API key to encrypt and save")


def _validate_provider(provider: str) -> str:
    p = (provider or "").strip().lower()
    if p not in db.SUPPORTED_API_KEY_PROVIDERS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider '{provider}'. Expected one of: {', '.join(db.SUPPORTED_API_KEY_PROVIDERS)}.",
        )
    return p


@router.get("", response_model=Dict[str, Dict[str, Any]])
def list_user_api_keys(current_user=Depends(get_current_user)):
    """Return configured status, safe masked preview, and verification metadata per provider."""
    result: Dict[str, Dict[str, Any]] = {}
    for p in db.SUPPORTED_API_KEY_PROVIDERS:
        rec = db.get_user_api_key_record(current_user.id, p)
        if rec and rec.get("encrypted_key"):
            masked: Optional[str] = None
            try:
                masked = _mask_key(decrypt_secret(rec["encrypted_key"]))
            except ValueError:
                masked = "••••••••"
            result[p] = {
                "configured": True,
                "masked_key": masked,
                "is_verified": bool(rec.get("is_verified", False)),
                "verified_at": rec.get("verified_at"),
            }
        else:
            result[p] = {
                "configured": False,
                "masked_key": None,
                "is_verified": False,
                "verified_at": None,
            }
    return result


@router.put("/{provider}")
def save_user_api_key(
    provider: str,
    payload: SaveApiKeyRequest,
    current_user=Depends(get_current_user),
):
    """Encrypt and save/update the authenticated user's API key for a provider."""
    p = _validate_provider(provider)
    raw_key = payload.api_key.strip()
    if not raw_key:
        raise HTTPException(status_code=400, detail="API key cannot be empty.")
    encrypted = encrypt_secret(raw_key)
    db.upsert_user_api_key(user_id=current_user.id, provider=p, encrypted_key=encrypted)
    logger.info("Saved encrypted API key for user_id=%s provider=%s", current_user.id, p)
    return {"provider": p, "saved": True}


@router.delete("/{provider}")
def remove_user_api_key(provider: str, current_user=Depends(get_current_user)):
    """Remove the authenticated user's saved API key for a provider."""
    p = _validate_provider(provider)
    deleted = db.delete_user_api_key(user_id=current_user.id, provider=p)
    logger.info("Deleted API key for user_id=%s provider=%s existed=%s", current_user.id, p, deleted)
    return {"provider": p, "deleted": deleted}


@router.post("/{provider}/reveal")
def reveal_user_api_key(provider: str, current_user=Depends(get_current_user)):
    """Decrypt and return the authenticated user's own key on explicit click. Never logs the key."""
    p = _validate_provider(provider)
    encrypted = db.get_user_encrypted_api_key(current_user.id, p)
    if not encrypted:
        raise HTTPException(status_code=404, detail=f"No saved key found for provider '{p}'.")
    plaintext = decrypt_secret(encrypted)
    return {"provider": p, "api_key": plaintext}


class TestApiKeyRequest(BaseModel):
    api_key: Optional[str] = Field(None, description="Optional unsaved key to test before saving")


def _lightweight_validate(provider: str, api_key: str, timeout: float = 15.0) -> Optional[str]:
    """Validate provider API key using lightweight GET /models endpoints. Returns error string or None."""
    key = (api_key or "").strip()
    if not key:
        return "401 Unauthorized (empty API key)"
    try:
        if provider == "openai":
            resp = requests.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {key}"},
                timeout=timeout,
            )
        elif provider == "groq":
            resp = requests.get(
                "https://api.groq.com/openai/v1/models",
                headers={"Authorization": f"Bearer {key}"},
                timeout=timeout,
            )
        elif provider == "anthropic":
            resp = requests.get(
                "https://api.anthropic.com/v1/models",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                timeout=timeout,
            )
        elif provider == "gemini":
            resp = requests.get(
                "https://generativelanguage.googleapis.com/v1beta/models",
                params={"key": key},
                timeout=timeout,
            )
        else:
            return f"400 unsupported provider: {provider}"

        if resp.status_code == 200:
            return None
        return f"HTTP {resp.status_code}: {resp.text[:200]}"
    except requests.exceptions.Timeout:
        return "timeout reaching provider"
    except requests.exceptions.RequestException as exc:
        return f"connection error: {type(exc).__name__}"


@router.post("/{provider}/test")
def test_user_api_key(
    provider: str,
    payload: Optional[TestApiKeyRequest] = None,
    current_user=Depends(get_current_user),
):
    """Lightweight authenticated provider validation check via GET /models. Never logs or exposes keys."""
    p = _validate_provider(provider)
    candidate_key = (payload.api_key or "").strip() if payload else ""
    if not candidate_key:
        encrypted = db.get_user_encrypted_api_key(current_user.id, p)
        if not encrypted:
            return {
                "provider": p,
                "status": "NOT_CONNECTED",
                "message": "Please connect this provider before using it.",
                "model": PROVIDER_DEFAULT_MODELS[p],
            }
        candidate_key = decrypt_secret(encrypted).strip()

    default_model = PROVIDER_DEFAULT_MODELS[p]
    err = _lightweight_validate(p, candidate_key)
    is_saved_key = not (payload and payload.api_key and payload.api_key.strip())
    if err:
        if is_saved_key:
            db.set_user_api_key_verification(current_user.id, p, False)
        return {
            "provider": p,
            "status": "CONNECTION_ERROR",
            "message": _sanitize_provider_error(err),
            "model": default_model,
        }
    if is_saved_key:
        db.set_user_api_key_verification(current_user.id, p, True)
    return {
        "provider": p,
        "status": "CONNECTED",
        "message": "Connection verified successfully.",
        "model": default_model,
    }


@router.get("/{provider}/models")
def list_provider_models(provider: str, current_user=Depends(get_current_user)):
    """Return configured supported models for a provider (honestly labeled as configured)."""
    p = _validate_provider(provider)
    return {
        "provider": p,
        "default_model": PROVIDER_DEFAULT_MODELS[p],
        "models": PROVIDER_SUPPORTED_MODELS[p],
        "source": "configured",
    }
