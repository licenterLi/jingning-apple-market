"""Add discussion threads and replies."""
from alembic import op
import sqlalchemy as sa

revision = "0007_discussions"
down_revision = "0006_township_planting_area"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    if "discussion_threads" not in tables:
        op.create_table(
            "discussion_threads",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("township_id", sa.String(36), sa.ForeignKey("townships.id"), nullable=True),
            sa.Column("variety_id", sa.String(36), sa.ForeignKey("apple_varieties.id"), nullable=True),
            sa.Column("title", sa.String(120), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="visible"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_discussion_threads_user_id", "discussion_threads", ["user_id"])
        op.create_index("ix_discussion_threads_township_id", "discussion_threads", ["township_id"])
        op.create_index("ix_discussion_threads_variety_id", "discussion_threads", ["variety_id"])
        op.create_index("ix_discussion_threads_status", "discussion_threads", ["status"])
    if "discussion_replies" not in tables:
        op.create_table(
            "discussion_replies",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("thread_id", sa.String(36), sa.ForeignKey("discussion_threads.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="visible"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_discussion_replies_thread_id", "discussion_replies", ["thread_id"])
        op.create_index("ix_discussion_replies_user_id", "discussion_replies", ["user_id"])
        op.create_index("ix_discussion_replies_status", "discussion_replies", ["status"])


def downgrade():
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "discussion_replies" in tables:
        op.drop_table("discussion_replies")
    if "discussion_threads" in tables:
        op.drop_table("discussion_threads")
