"""Authenticated endpoints for per-user encrypted BYOK API key storage."""

import logging
from typing import Dict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import database as db
from backend.crypto import encrypt_secret
from backend.security import get_current_user

logger = logging.getLogger("PromptOpt.UserKeys")
router = APIRouter(prefix="/users/api-keys", tags=["User API Keys"])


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


@router.get("", response_model=Dict[str, bool])
def list_user_api_keys(current_user=Depends(get_current_user)):
    """Return ONLY boolean flags indicating which providers have a saved encrypted key."""
    return db.get_user_api_key_status(current_user.id)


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
