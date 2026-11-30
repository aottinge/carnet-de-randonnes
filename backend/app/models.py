"""Modèles ORM (tables de la base)."""

from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import CHAR, DateTime, Float, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Randonnee(Base):
    """Une randonnée importée depuis un fichier GPX.

    Les statistiques sont calculées une fois pour toutes à l'import, ce qui rend la
    liste rapide : la géométrie n'est lue que sur la page de détail et la carte.
    """

    __tablename__ = "randonnee"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(200))
    date_debut: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Statistiques (mètres, secondes)
    distance_m: Mapped[float] = mapped_column(Float)
    denivele_positif_m: Mapped[float] = mapped_column(Float)
    denivele_negatif_m: Mapped[float] = mapped_column(Float)
    duree_s: Mapped[int | None] = mapped_column(Integer)
    altitude_max_m: Mapped[float | None] = mapped_column(Float)  # NULL si le GPX n'a pas d'altitude
    altitude_min_m: Mapped[float | None] = mapped_column(Float)
    nb_points: Mapped[int] = mapped_column(Integer)

    # Tracé : longitude, latitude et altitude (Z) en WGS 84.
    # L'index spatial GiST est déclaré explicitement plus bas.
    trace: Mapped[str] = mapped_column(Geometry("LINESTRINGZ", srid=4326, spatial_index=False))

    # Fichier d'origine : nom, empreinte (anti-doublon) et contenu complet,
    # conservé pour pouvoir recalculer les statistiques si l'algorithme évolue.
    nom_fichier: Mapped[str] = mapped_column(String(255))
    empreinte_sha256: Mapped[str] = mapped_column(CHAR(64), unique=True)
    gpx_original: Mapped[str] = mapped_column(Text)

    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_randonnee_trace", "trace", postgresql_using="gist"),
        Index("idx_randonnee_date", date_debut.desc()),
    )
