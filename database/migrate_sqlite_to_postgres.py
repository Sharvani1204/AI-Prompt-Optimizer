"""
Safe, idempotent SQLite-to-PostgreSQL data migration utility.
Reads from promptopt.db without modifying or deleting it, and inserts
missing records into the target DATABASE_URL.
"""

import os
import sqlite3
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.connection import Base, DATABASE_PATH, DATABASE_URL
from database.models import (
    FeedbackRecord,
    OptimizedPromptRecord,
    PromptRecord,
    ResponseRecord,
    SessionRecord,
    UserRecord,
)


def _parse_dt(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        return datetime.fromisoformat(str(val).replace("Z", ""))
    except ValueError:
        return None


def migrate_sqlite_to_postgres(
    sqlite_path: str = DATABASE_PATH,
    target_url: str = DATABASE_URL,
) -> dict:
    if not os.path.exists(sqlite_path):
        raise FileNotFoundError(f"Source SQLite database not found: {sqlite_path}")

    target_engine = create_engine(target_url, pool_pre_ping=True)
    Base.metadata.create_all(bind=target_engine)
    TargetSession = sessionmaker(bind=target_engine)

    counts = {"users": 0, "sessions": 0, "prompts": 0, "optimized_prompts": 0, "responses": 0, "feedbacks": 0}

    with sqlite3.connect(sqlite_path) as src, TargetSession() as dst:
        src.row_factory = sqlite3.Row
        tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

        if "users" in tables:
            for row in src.execute("SELECT * FROM users").fetchall():
                if not dst.query(UserRecord).filter(UserRecord.id == row["id"]).first():
                    dst.add(UserRecord(
                        id=row["id"],
                        full_name=row["full_name"],
                        email=row["email"],
                        password_hash=row["password_hash"],
                        created_at=_parse_dt(row["created_at"]),
                    ))
                    counts["users"] += 1
            dst.commit()

        if "prompts" in tables:
            for row in src.execute("SELECT * FROM prompts").fetchall():
                if not dst.query(PromptRecord).filter(PromptRecord.id == row["id"]).first():
                    dst.add(PromptRecord(
                        id=row["id"],
                        user_id=row["user_id"] if "user_id" in row.keys() else None,
                        prompt_text=row["prompt_text"],
                        clarity=row["clarity"],
                        context=row["context"],
                        specificity=row["specificity"],
                        intent=row["intent"],
                        constraints=row["constraints"],
                        output_format=row["output_format"],
                        examples=row["examples"],
                        overall_score=row["overall_score"],
                        grade=row["grade"],
                        weaknesses_json=row["weaknesses_json"],
                        created_at=_parse_dt(row["created_at"]),
                    ))
                    counts["prompts"] += 1
            dst.commit()

        if "optimized_prompts" in tables:
            for row in src.execute("SELECT * FROM optimized_prompts").fetchall():
                if not dst.query(OptimizedPromptRecord).filter(OptimizedPromptRecord.id == row["id"]).first():
                    dst.add(OptimizedPromptRecord(
                        id=row["id"],
                        prompt_id=row["prompt_id"],
                        optimized_text=row["optimized_text"],
                        prompting_technique=row["prompting_technique"],
                        optimized_score=row["optimized_score"],
                        iterations=row["iterations"],
                        candidates_tested=row["candidates_tested"],
                        history_json=row["history_json"],
                        created_at=_parse_dt(row["created_at"]),
                    ))
                    counts["optimized_prompts"] += 1
            dst.commit()

        if "responses" in tables:
            for row in src.execute("SELECT * FROM responses").fetchall():
                if not dst.query(ResponseRecord).filter(ResponseRecord.id == row["id"]).first():
                    dst.add(ResponseRecord(
                        id=row["id"],
                        prompt_id=row["prompt_id"],
                        model_name=row["model_name"],
                        original_response=row["original_response"],
                        optimized_response=row["optimized_response"],
                        relevance=row["relevance"],
                        accuracy=row["accuracy"],
                        completeness=row["completeness"],
                        coherence=row["coherence"],
                        helpfulness=row["helpfulness"],
                        semantic_similarity=row["semantic_similarity"],
                        overall_score=row["overall_score"],
                        improvement=row["improvement"],
                        better_response=row["better_response"],
                        created_at=_parse_dt(row["created_at"]),
                    ))
                    counts["responses"] += 1
            dst.commit()

        if "feedbacks" in tables:
            for row in src.execute("SELECT * FROM feedbacks").fetchall():
                if not dst.query(FeedbackRecord).filter(FeedbackRecord.id == row["id"]).first():
                    dst.add(FeedbackRecord(
                        id=row["id"],
                        prompt_id=row["prompt_id"],
                        rating=row["rating"],
                        comments=row["comments"],
                        created_at=_parse_dt(row["created_at"]),
                    ))
                    counts["feedbacks"] += 1
            dst.commit()

    return counts


if __name__ == "__main__":
    migrated = migrate_sqlite_to_postgres()
    print("SQLite-to-PostgreSQL migration complete:", migrated)
