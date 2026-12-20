import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

logger = logging.getLogger("PromptOpt.Config")

APP_TITLE = "PromptOpt API"
APP_DESCRIPTION = "Backend API for AI Prompt Optimization and Evaluation (IEEE Research)"
APP_VERSION = "1.0.0"

CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

FERNET_ENCRYPTION_KEY = os.environ.get("FERNET_ENCRYPTION_KEY", "").strip()
if not FERNET_ENCRYPTION_KEY:
    # Deterministic dev-only fallback key warning; production MUST set FERNET_ENCRYPTION_KEY
    logger.warning(
        "FERNET_ENCRYPTION_KEY is not set. Using a temporary development fallback key. "
        "Set FERNET_ENCRYPTION_KEY in .env for persistent production encryption."
    )
    FERNET_ENCRYPTION_KEY = "ZGV2LW9ubHktcHJvbXB0b3B0LWZlcm5ldC1rZXktMzI="  # 32-byte urlsafe base64
