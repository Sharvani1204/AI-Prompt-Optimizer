"""Authenticated endpoints for per-user encrypted BYOK API key storage."""

import logging
from typing import Any, Dict, Optional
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
    """Convert raw provider error messages into safe, user-friendly text without leaking secrets."""
    low = (raw_error or "").lower()
    if any(k in low for k in ("401", "403", "invalid", "api key", "auth", "unauthorized", "permission")):
        return "Invalid API key. Please check your credentials."
    if any(k in low for k in ("429", "quota", "rate limit", "billing")):
        return "Your provider account may have insufficient quota or reached a rate limit."
    if any(k in low for k in ("model", "not found", "404")):
        return "This model is not available for your account."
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
    """Return configured status and safe masked key preview per provider (never plaintext)."""
    result: Dict[str, Dict[str, Any]] = {}
    for p in db.SUPPORTED_API_KEY_PROVIDERS:
        encrypted = db.get_user_encrypted_api_key(current_user.id, p)
        if encrypted:
            masked: Optional[str] = None
            try:
                masked = _mask_key(decrypt_secret(encrypted))
            except ValueError:
                masked = "••••••••"
            result[p] = {"configured": True, "masked_key": masked}
        else:
            result[p] = {"configured": False, "masked_key": None}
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


@router.post("/{provider}/test")
def test_user_api_key(
    provider: str,
    payload: Optional[TestApiKeyRequest] = None,
    current_user=Depends(get_current_user),
):
    """Lightweight authenticated provider validation check. Never exposes or logs raw keys."""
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
        candidate_key = decrypt_secret(encrypted)

    default_model = PROVIDER_DEFAULT_MODELS[p]
    adapter = get_provider(default_model, api_key=candidate_key, timeout=15.0)
    res = adapter.generate(prompt="Reply with OK.", model_name=default_model, max_tokens=8, temperature=0.0)
    if res.error:
        return {
            "provider": p,
            "status": "CONNECTION_ERROR",
            "message": _sanitize_provider_error(res.error),
            "model": default_model,
        }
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
