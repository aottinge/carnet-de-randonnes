"""Point d'entrée de l'API FastAPI du carnet de randonnées."""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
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

# Le front déployé sur GitHub Pages est sur un autre domaine que l'API :
# il faut l'autoriser explicitement (CORS). En local, le proxy Vite suffit.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://aottinge.github.io", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(randonnees.router)


@app.get("/api/sante", tags=["Supervision"], summary="Vérifie que l'API et la base répondent")
def sante(session: Session = Depends(obtenir_session)) -> dict:
    version_postgis = session.execute(text("SELECT postgis_lib_version()")).scalar_one()
    return {"statut": "ok", "postgis": version_postgis}
