"""Replace phone verification login with username/password accounts."""
from alembic import op
import sqlalchemy as sa

revision = "0005_username_password_auth"
down_revision = "0004_spatial_indexes"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("users")}
    if "username" not in columns:
        op.add_column("users", sa.Column("username", sa.String(80), nullable=True))
    if "password_hash" not in columns:
        op.add_column("users", sa.Column("password_hash", sa.String(255), nullable=True))
    # Existing phone-only accounts remain in the table; new username accounts
    # must not need to invent or expose a phone identifier.
    if "phone_hash" in columns:
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("users") as batch:
                batch.alter_column("phone_hash", existing_type=sa.String(64), nullable=True)
                batch.alter_column("phone_masked", existing_type=sa.String(30), nullable=True)
        else:
            op.alter_column("users", "phone_hash", existing_type=sa.String(64), nullable=True)
            op.alter_column("users", "phone_masked", existing_type=sa.String(30), nullable=True)
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("users")}
    if "ix_users_username" not in indexes:
        op.create_index("ix_users_username", "users", ["username"], unique=True)


def downgrade():
    bind = op.get_bind()
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("users")}
    if "ix_users_username" in indexes:
        op.drop_index("ix_users_username", table_name="users")
    columns = {column["name"] for column in sa.inspect(bind).get_columns("users")}
    if "password_hash" in columns:
        op.drop_column("users", "password_hash")
    if "username" in columns:
        op.drop_column("users", "username")
    # Old accounts can still lack phone fields only if the migration is
    # incorrectly reversed after new accounts were created; leave columns nullable.
