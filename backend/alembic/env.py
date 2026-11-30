"""Environnement d'exécution des migrations Alembic."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import reglages
from app.db import Base
import app.models  # noqa: F401  (import nécessaire pour que les modèles soient connus d'Alembic)

config = context.config
# Les tests peuvent fournir leur propre URL (base de test) ; sinon on prend celle de la configuration
if not config.get_main_option("sqlalchemy.url"):
    # Les « % » (caractères encodés du mot de passe) sont doublés : configparser les interpréterait sinon
    config.set_main_option("sqlalchemy.url", reglages.database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

metadata_cible = Base.metadata


def inclure_objet(objet, nom, type_, reflechi, compare_a) -> bool:
    """Ignore les tables internes de PostGIS (ex. spatial_ref_sys) lors de l'autogénération."""
    if type_ == "table" and reflechi and compare_a is None:
        return False
    return True


def migrations_hors_ligne() -> None:
    """Génère le SQL sans se connecter à la base (alembic upgrade --sql)."""
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=metadata_cible, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def migrations_en_ligne() -> None:
    """Applique les migrations directement sur la base."""
    moteur = engine_from_config(config.get_section(config.config_ini_section, {}), poolclass=pool.NullPool)
    with moteur.connect() as connexion:
        context.configure(connection=connexion, target_metadata=metadata_cible, include_object=inclure_objet)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    migrations_hors_ligne()
else:
    migrations_en_ligne()
