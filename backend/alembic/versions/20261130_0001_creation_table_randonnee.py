"""Création de la table randonnee

Révision : 0001
Précédente :
Créée le : 2026-11-30
"""

import geoalchemy2
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # L'image PostGIS active déjà l'extension, mais on ne s'en remet pas à ce détail
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "randonnee",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("nom", sa.String(200), nullable=False),
        sa.Column("date_debut", sa.DateTime(timezone=True), nullable=True),
        sa.Column("distance_m", sa.Float(), nullable=False),
        sa.Column("denivele_positif_m", sa.Float(), nullable=False),
        sa.Column("denivele_negatif_m", sa.Float(), nullable=False),
        sa.Column("duree_s", sa.Integer(), nullable=True),
        sa.Column("altitude_max_m", sa.Float(), nullable=True),
        sa.Column("altitude_min_m", sa.Float(), nullable=True),
        sa.Column("nb_points", sa.Integer(), nullable=False),
        sa.Column(
            "trace",
            geoalchemy2.Geometry("LINESTRINGZ", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column("nom_fichier", sa.String(255), nullable=False),
        sa.Column("empreinte_sha256", sa.CHAR(64), nullable=False, unique=True),
        sa.Column("gpx_original", sa.Text(), nullable=False),
        sa.Column("cree_le", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_randonnee_trace", "randonnee", ["trace"], postgresql_using="gist")
    op.create_index("idx_randonnee_date", "randonnee", [sa.text("date_debut DESC")])


def downgrade() -> None:
    op.drop_index("idx_randonnee_date", table_name="randonnee")
    op.drop_index("idx_randonnee_trace", table_name="randonnee")
    op.drop_table("randonnee")
