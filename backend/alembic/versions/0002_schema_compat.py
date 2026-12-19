"""Add fields introduced while the initial local Phase 1 build was evolving.

Fresh databases already receive these fields from the initial metadata snapshot;
guards keep upgrade safe for databases that ran that snapshot earlier.
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_schema_compat"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind(); inspector = sa.inspect(bind)
    for table, name in [("counties","geometry_json"),("counties","source_id"),("townships","geometry_json"),("townships","source_id")]:
        if name not in {c["name"] for c in inspector.get_columns(table)}:
            col = sa.Column(name, sa.Text() if name == "geometry_json" else sa.String(36), nullable=True)
            if name == "source_id": col.foreign_keys.add(sa.ForeignKey("administrative_sources.id"))
            op.add_column(table,col)
    if "user_permissions" not in inspector.get_table_names():
        op.create_table("user_permissions", sa.Column("id",sa.String(36),primary_key=True),
                        sa.Column("role",sa.String(30),nullable=False),sa.Column("permission",sa.String(100),nullable=False),
                        sa.UniqueConstraint("role","permission"))
        op.create_index("ix_user_permissions_role","user_permissions",["role"])
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        from geoalchemy2 import Geometry
        for table in ("counties","townships","villages"):
            if "geometry" not in {c["name"] for c in sa.inspect(bind).get_columns(table)}:
                op.add_column(table,sa.Column("geometry",Geometry(geometry_type="GEOMETRY",srid=4326),nullable=True))

def downgrade():
    bind=op.get_bind()
    if "user_permissions" in sa.inspect(bind).get_table_names():
        op.drop_index("ix_user_permissions_role",table_name="user_permissions");op.drop_table("user_permissions")
    for table,name in [("townships","source_id"),("townships","geometry_json"),("counties","source_id"),("counties","geometry_json")]:
        if name in {c["name"] for c in sa.inspect(bind).get_columns(table)}: op.drop_column(table,name)
