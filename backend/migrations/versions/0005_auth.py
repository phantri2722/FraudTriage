"""Case service users, sessions and login throttling."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema = "cases" if op.get_context().dialect.name == "postgresql" else None
    op.create_table(
        "auth_users",
        sa.Column("username", sa.String(64), primary_key=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("disabled", sa.Boolean(), nullable=False),
        schema=schema,
    )
    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("username", sa.String(64), sa.ForeignKey(f"{schema}.auth_users.username" if schema else "auth_users.username"), nullable=False),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        schema=schema,
    )
    op.create_index("ix_auth_sessions_username", "auth_sessions", ["username"], schema=schema)
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"], schema=schema)
    op.create_table(
        "auth_login_attempts",
        sa.Column("username", sa.String(64), primary_key=True),
        sa.Column("failures", sa.Integer(), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        schema=schema,
    )


def downgrade() -> None:
    schema = "cases" if op.get_context().dialect.name == "postgresql" else None
    op.drop_table("auth_login_attempts", schema=schema)
    op.drop_table("auth_sessions", schema=schema)
    op.drop_table("auth_users", schema=schema)
