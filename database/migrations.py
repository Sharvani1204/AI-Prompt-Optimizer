from sqlalchemy import inspect, text
from .connection import engine


def run_migrations() -> None:
    """Dialect-agnostic idempotent schema migrations using SQLAlchemy Inspector."""
    inspector = inspect(engine)

    with engine.begin() as conn:
        if inspector.has_table("prompts"):
            prompt_cols = {col["name"] for col in inspector.get_columns("prompts")}
            if "user_id" not in prompt_cols:
                conn.execute(text("ALTER TABLE prompts ADD COLUMN user_id INTEGER REFERENCES users(id)"))

        if inspector.has_table("sessions"):
            session_cols = {col["name"] for col in inspector.get_columns("sessions")}
            if "expires_at" not in session_cols:
                conn.execute(text("ALTER TABLE sessions ADD COLUMN expires_at TIMESTAMP"))
