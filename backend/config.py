import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

APP_TITLE = "PromptOpt API"
APP_DESCRIPTION = "Backend API for AI Prompt Optimization and Evaluation (IEEE Research)"
APP_VERSION = "1.0.0"

CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
