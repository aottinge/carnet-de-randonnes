"""Configuration de l'application, lue depuis les variables d'environnement."""

from pydantic_settings import BaseSettings


class Reglages(BaseSettings):
    # URL de connexion SQLAlchemy (driver psycopg 3)
    database_url: str = "postgresql+psycopg://randos:randos@localhost:5432/randos"

    # Taille maximale d'un fichier GPX importé (10 Mo suffisent largement pour une rando)
    taille_max_gpx_octets: int = 10 * 1024 * 1024


reglages = Reglages()
