"""Track administrative changes outside quote review."""
from alembic import op
import sqlalchemy as sa

revision = "0003_admin_action_log"
down_revision = "0002_schema_compat"
branch_labels = None
depends_on = None

def upgrade():
    if "admin_action_logs" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("admin_action_logs",sa.Column("id",sa.String(36),primary_key=True),
                        sa.Column("actor_id",sa.String(36),sa.ForeignKey("users.id"),nullable=False),
                        sa.Column("action",sa.String(80),nullable=False),sa.Column("entity_type",sa.String(40),nullable=False),
                        sa.Column("entity_id",sa.String(36)),sa.Column("reason",sa.String(500),nullable=False),
                        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
        op.create_index("ix_admin_action_logs_actor_id","admin_action_logs",["actor_id"])

def downgrade():
    if "admin_action_logs" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_index("ix_admin_action_logs_actor_id",table_name="admin_action_logs");op.drop_table("admin_action_logs")
