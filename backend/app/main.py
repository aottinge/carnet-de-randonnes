"""Point d'entrée de l'API FastAPI du carnet de randonnées."""

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import obtenir_session
from app.routers import randonnees

app = FastAPI(
    title="Carnet de randonnées des Vosges",
    description=(
        "API d'import et de consultation de traces GPX.\n\n"
        "Les distances sont en mètres, les durées en secondes. Le dénivelé est calculé "
        "sur l'altitude lissée (moyenne glissante sur 50 m puis seuil d'hystérésis de 3 m)."
    ),
    version="0.1.0",
)

app.include_router(randonnees.router)


@app.get("/api/sante", tags=["Supervision"], summary="Vérifie que l'API et la base répondent")
def sante(session: Session = Depends(obtenir_session)) -> dict:
    version_postgis = session.execute(text("SELECT postgis_lib_version()")).scalar_one()
    return {"statut": "ok", "postgis": version_postgis}
