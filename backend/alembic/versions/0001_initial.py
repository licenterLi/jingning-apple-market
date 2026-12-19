"""Create the initial market schema and optional PostGIS geometry."""
from alembic import op
import sqlalchemy as sa
from app.db.session import Base
from app.models import entities  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "postgresql":
        from geoalchemy2 import Geometry
        op.add_column("counties", sa.Column("geometry", Geometry(geometry_type="GEOMETRY", srid=4326), nullable=True))
        op.add_column("townships", sa.Column("geometry", Geometry(geometry_type="GEOMETRY", srid=4326), nullable=True))
        op.add_column("villages", sa.Column("geometry", Geometry(geometry_type="GEOMETRY", srid=4326), nullable=True))
        op.create_index("ix_counties_geometry", "counties", ["geometry"], postgresql_using="gist")
        op.create_index("ix_townships_geometry", "townships", ["geometry"], postgresql_using="gist")
        op.create_index("ix_villages_geometry", "villages", ["geometry"], postgresql_using="gist")

def downgrade():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_column("villages", "geometry"); op.drop_column("townships", "geometry"); op.drop_column("counties", "geometry")
    Base.metadata.drop_all(bind=bind)
