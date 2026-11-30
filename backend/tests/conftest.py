"""Fixtures pytest pour les tests d'API.

Les tests d'API utilisent une base dédiée « <base>_test » sur le même serveur PostGIS,
créée et migrée avec Alembic au début de la session de tests : cela vérifie aussi
que les migrations s'appliquent correctement. Les données de développement ne sont
jamais touchées.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.config import reglages
from app.db import obtenir_session
from app.main import app

DOSSIER_BACKEND = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def url_test():
    url = make_url(reglages.database_url)
    url_test = url.set(database=f"{url.database}_test")

    # Création de la base de test (CREATE DATABASE ne peut pas s'exécuter dans une transaction)
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connexion:
        existe = connexion.scalar(text("SELECT 1 FROM pg_database WHERE datname = :nom"), {"nom": url_test.database})
        if not existe:
            connexion.execute(text(f'CREATE DATABASE "{url_test.database}"'))
    admin.dispose()

    # Application des migrations Alembic sur la base de test
    config = Config(str(DOSSIER_BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(DOSSIER_BACKEND / "alembic"))
    config.set_main_option("sqlalchemy.url", url_test.render_as_string(hide_password=False))
    command.upgrade(config, "head")
    return url_test


@pytest.fixture()
def client(url_test):
    """Client HTTP de test branché sur la base de test, vidée avant chaque test."""
    moteur = create_engine(url_test)
    with moteur.begin() as connexion:
        connexion.execute(text("TRUNCATE randonnee RESTART IDENTITY"))
    fabrique = sessionmaker(bind=moteur, expire_on_commit=False)

    def session_de_test():
        with fabrique() as session:
            yield session

    app.dependency_overrides[obtenir_session] = session_de_test
    with TestClient(app) as client_http:
        yield client_http
    app.dependency_overrides.clear()
    moteur.dispose()
