"""Add spatial indexes for the optional PostGIS geometry columns."""
from alembic import op
import sqlalchemy as sa

revision = "0004_spatial_indexes"
down_revision = "0003_admin_action_log"
branch_labels = None
depends_on = None

def upgrade():
    bind=op.get_bind()
    if bind.dialect.name!="postgresql": return
    inspector=sa.inspect(bind)
    for table in ("counties","townships","villages"):
        columns={c["name"] for c in inspector.get_columns(table)}
        indexes={i["name"] for i in inspector.get_indexes(table)}
        if "geometry" in columns and f"ix_{table}_geometry" not in indexes:
            op.create_index(f"ix_{table}_geometry",table,["geometry"],postgresql_using="gist")

def downgrade():
    bind=op.get_bind()
    if bind.dialect.name!="postgresql": return
    inspector=sa.inspect(bind)
    for table in ("villages","townships","counties"):
        if f"ix_{table}_geometry" in {i["name"] for i in inspector.get_indexes(table)}:
            op.drop_index(f"ix_{table}_geometry",table_name=table)
