"""add google auth

Revision ID: 5e11fc61d0c4
Revises: 402037715364
Create Date: 2026-02-27
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers
revision: str = "5e11fc61d0c4"
down_revision: Union[str, None] = "402037715364"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add google_id and profile_picture_url to users
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("google_id", sa.String(255), nullable=True))
        batch_op.add_column(sa.Column("profile_picture_url", sa.String(500), nullable=True))
        batch_op.alter_column("password_hash", existing_type=sa.String(255), nullable=True)
        batch_op.alter_column("email", existing_type=sa.String(255), nullable=True)
        batch_op.create_index("ix_users_google_id", ["google_id"], unique=True)

    # Create refresh_tokens table
    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("revoked", sa.Boolean(), server_default=sa.false_()),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_table("refresh_tokens")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_google_id")
        batch_op.drop_column("profile_picture_url")
        batch_op.drop_column("google_id")
        batch_op.alter_column("password_hash", existing_type=sa.String(255), nullable=False)
        batch_op.alter_column("email", existing_type=sa.String(255), nullable=False)
