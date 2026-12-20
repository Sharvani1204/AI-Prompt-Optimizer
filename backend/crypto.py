"""Fernet encryption helpers for storing user BYOK API keys at rest."""

import logging
from cryptography.fernet import Fernet, InvalidToken
from backend.config import FERNET_ENCRYPTION_KEY

logger = logging.getLogger("PromptOpt.Crypto")

_fernet = Fernet(FERNET_ENCRYPTION_KEY.encode("utf-8"))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a plaintext API key into a UTF-8 Fernet token. Never logs the secret."""
    if not plaintext or not plaintext.strip():
        raise ValueError("Cannot encrypt an empty API key.")
    return _fernet.encrypt(plaintext.strip().encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a stored Fernet token in memory. Never logs the decrypted secret."""
    if not ciphertext:
        raise ValueError("Cannot decrypt an empty token.")
    try:
        return _fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        logger.error("Failed to decrypt stored API key (invalid encryption key or corrupted token).")
        raise ValueError("Stored API key could not be decrypted. Check FERNET_ENCRYPTION_KEY.") from exc
