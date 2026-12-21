"""add user_api_keys table or verification columns

Revision ID: 0003_api_key_verify
Revises: 0002_add_prompt_name
Create Date: 2026-12-21
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision = "0003_api_key_verify"
down_revision = "0002_add_prompt_name"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = inspector.get_table_names()

    if "user_api_keys" not in tables:
        op.create_table(
            "user_api_keys",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("provider", sa.String(length=32), nullable=False),
            sa.Column("encrypted_key", sa.Text(), nullable=False),
            sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("verified_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("user_id", "provider", name="uq_user_provider_api_key"),
        )
        op.create_index("ix_user_api_keys_id", "user_api_keys", ["id"])
        op.create_index("ix_user_api_keys_user_id", "user_api_keys", ["user_id"])
    else:
        existing_cols = {c["name"] for c in inspector.get_columns("user_api_keys")}
        with op.batch_alter_table("user_api_keys") as batch_op:
            if "is_verified" not in existing_cols:
                batch_op.add_column(
                    sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false())
                )
            if "verified_at" not in existing_cols:
                batch_op.add_column(sa.Column("verified_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    if "user_api_keys" not in inspector.get_table_names():
        return

    existing_cols = {c["name"] for c in inspector.get_columns("user_api_keys")}
    with op.batch_alter_table("user_api_keys") as batch_op:
        if "verified_at" in existing_cols:
            batch_op.drop_column("verified_at")
        if "is_verified" in existing_cols:
            batch_op.drop_column("is_verified")
