"""Initial PostgreSQL schema

Revision ID: 0001
Revises:
Create Date: 2026-12-20
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token", sa.String(128), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_sessions_token", "sessions", ["token"], unique=True)

    op.create_table(
        "prompts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("prompt_text", sa.Text(), nullable=False),
        sa.Column("clarity", sa.Float(), default=0.0),
        sa.Column("context", sa.Float(), default=0.0),
        sa.Column("specificity", sa.Float(), default=0.0),
        sa.Column("intent", sa.Float(), default=0.0),
        sa.Column("constraints", sa.Float(), default=0.0),
        sa.Column("output_format", sa.Float(), default=0.0),
        sa.Column("examples", sa.Float(), default=0.0),
        sa.Column("overall_score", sa.Float(), default=0.0),
        sa.Column("grade", sa.String(10), default="F"),
        sa.Column("weaknesses_json", sa.Text(), default="[]"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_prompts_user_id", "prompts", ["user_id"])

    op.create_table(
        "optimized_prompts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("prompt_id", sa.Integer(), sa.ForeignKey("prompts.id"), nullable=False),
        sa.Column("optimized_text", sa.Text(), nullable=False),
        sa.Column("prompting_technique", sa.String(50), default="Zero-Shot"),
        sa.Column("optimized_score", sa.Float(), default=0.0),
        sa.Column("iterations", sa.Integer(), default=0),
        sa.Column("candidates_tested", sa.Integer(), default=0),
        sa.Column("history_json", sa.Text(), default="[]"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "responses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("prompt_id", sa.Integer(), sa.ForeignKey("prompts.id"), nullable=False),
        sa.Column("model_name", sa.String(50), default="Simulated-LLM"),
        sa.Column("original_response", sa.Text(), nullable=False),
        sa.Column("optimized_response", sa.Text(), nullable=False),
        sa.Column("relevance", sa.Float(), default=0.0),
        sa.Column("accuracy", sa.Float(), default=0.0),
        sa.Column("completeness", sa.Float(), default=0.0),
        sa.Column("coherence", sa.Float(), default=0.0),
        sa.Column("helpfulness", sa.Float(), default=0.0),
        sa.Column("semantic_similarity", sa.Float(), default=0.0),
        sa.Column("overall_score", sa.Float(), default=0.0),
        sa.Column("improvement", sa.Float(), default=0.0),
        sa.Column("better_response", sa.String(20), default="optimized"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "feedbacks",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("prompt_id", sa.Integer(), sa.ForeignKey("prompts.id"), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comments", sa.Text(), default=""),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("feedbacks")
    op.drop_table("responses")
    op.drop_table("optimized_prompts")
    op.drop_table("prompts")
    op.drop_table("sessions")
    op.drop_table("users")
