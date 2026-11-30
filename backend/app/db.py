"""Connexion à la base PostgreSQL/PostGIS via SQLAlchemy."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import reglages

# pool_pre_ping : vérifie la connexion avant usage (utile si la base redémarre)
moteur = create_engine(reglages.database_url, pool_pre_ping=True)
FabriqueSession = sessionmaker(bind=moteur, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Classe mère de tous les modèles ORM."""


def obtenir_session() -> Iterator[Session]:
    """Dépendance FastAPI : fournit une session par requête et la ferme ensuite."""
    with FabriqueSession() as session:
        yield session
