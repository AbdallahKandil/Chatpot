"""Add users and give chats and documents an owner."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
    )
    # Nullable: old rows are kept, but nobody owns them, so nobody sees them.
    for table in ("conversations", "documents"):
        op.add_column(table, sa.Column("user_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(f"fk_{table}_user", table, "users", ["user_id"], ["id"], ondelete="CASCADE")
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])


def downgrade() -> None:
    for table in ("conversations", "documents"):
        op.drop_column(table, "user_id")
    op.drop_table("users")
