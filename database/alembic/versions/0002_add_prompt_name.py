"""add prompts.prompt_name nullable column

Revision ID: 0002_add_prompt_name
Revises: 0001
Create Date: 2026-12-21
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0002_add_prompt_name"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("prompts") as batch_op:
        batch_op.add_column(sa.Column("prompt_name", sa.String(length=200), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("prompts") as batch_op:
        batch_op.drop_column("prompt_name")
