"""Add verified apple orchard area (mu) to townships."""
from alembic import op
import sqlalchemy as sa

revision = "0006_township_planting_area"
down_revision = "0005_username_password_auth"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("townships")}
    if "planting_area_mu" not in columns:
        op.add_column("townships", sa.Column("planting_area_mu", sa.Float(), nullable=True))


def downgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("townships")}
    if "planting_area_mu" in columns:
        op.drop_column("townships", "planting_area_mu")
