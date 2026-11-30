"""Routes REST de gestion des randonnées."""

import hashlib
import json
from pathlib import PurePath

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import reglages
from app.db import obtenir_session
from app.models import Randonnee
from app.schemas import Erreur, PointProfil, RandonneeDetail, RandonneeResume, Renommage
from app.services.calculs import Point, calculer_profil, calculer_statistiques
from app.services.gpx_parser import GpxInvalide, parser_gpx

router = APIRouter(prefix="/api/randonnees", tags=["Randonnées"])

# Tolérance de simplification des tracés pour la carte globale, en degrés (≈ 5 m)
TOLERANCE_SIMPLIFICATION_DEG = 0.00005

REPONSE_404 = {404: {"model": Erreur, "description": "Randonnée introuvable"}}


def _obtenir_ou_404(session: Session, id_rando: int) -> Randonnee:
    rando = session.get(Randonnee, id_rando)
    if rando is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Randonnée introuvable")
    return rando


def _ewkt_linestring_z(points: list[Point]) -> str:
    """Construit la géométrie au format EWKT. Sans altitude dans le GPX, Z vaut 0."""
    coordonnees = ", ".join(f"{p.lon} {p.lat} {p.altitude or 0}" for p in points)
    return f"SRID=4326;LINESTRING Z ({coordonnees})"


def _trace_geojson(session: Session, id_rando: int) -> dict:
    """Tracé GeoJSON calculé par PostGIS (6 décimales ≈ 10 cm de précision)."""
    texte = session.scalar(select(func.ST_AsGeoJSON(Randonnee.trace, 6)).where(Randonnee.id == id_rando))
    return json.loads(texte)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=RandonneeResume,
    summary="Importer un fichier GPX",
    responses={
        409: {"model": Erreur, "description": "Ce fichier a déjà été importé"},
        413: {"model": Erreur, "description": "Fichier trop volumineux"},
        422: {"model": Erreur, "description": "Fichier GPX invalide"},
    },
)
async def importer(fichier: UploadFile = File(description="Fichier .gpx"), session: Session = Depends(obtenir_session)):
    """Parse le GPX, calcule les statistiques et enregistre la randonnée."""
    contenu = await fichier.read(reglages.taille_max_gpx_octets + 1)
    if len(contenu) > reglages.taille_max_gpx_octets:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Fichier trop volumineux (10 Mo maximum)")

    empreinte = hashlib.sha256(contenu).hexdigest()
    existante = session.scalar(select(Randonnee.id).where(Randonnee.empreinte_sha256 == empreinte))
    if existante is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Ce fichier a déjà été importé (randonnée n°{existante})")

    try:
        trace = parser_gpx(contenu)
    except GpxInvalide as erreur:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(erreur)) from erreur

    stats = calculer_statistiques(trace.points)
    nom_fichier = PurePath(fichier.filename or "trace.gpx").name
    rando = Randonnee(
        # À défaut de nom dans le GPX, on prend le nom du fichier sans l'extension
        nom=(trace.nom or PurePath(nom_fichier).stem)[:200],
        date_debut=stats.date_debut,
        distance_m=stats.distance_m,
        denivele_positif_m=stats.denivele_positif_m,
        denivele_negatif_m=stats.denivele_negatif_m,
        duree_s=stats.duree_s,
        altitude_max_m=stats.altitude_max_m,
        altitude_min_m=stats.altitude_min_m,
        nb_points=stats.nb_points,
        trace=_ewkt_linestring_z(trace.points),
        nom_fichier=nom_fichier[:255],
        empreinte_sha256=empreinte,
        gpx_original=contenu.decode("utf-8-sig"),
    )
    session.add(rando)
    session.commit()
    session.refresh(rando)
    return rando


@router.get("", response_model=list[RandonneeResume], summary="Lister les randonnées")
def lister(session: Session = Depends(obtenir_session)):
    """Toutes les randonnées, de la plus récente à la plus ancienne (sans le tracé)."""
    requete = select(Randonnee).order_by(
        Randonnee.date_debut.desc().nulls_last(), Randonnee.cree_le.desc()
    )
    return session.scalars(requete).all()


# Déclarée avant /{id_rando} pour que « geojson » ne soit pas pris pour un identifiant
@router.get("/geojson", summary="Toutes les traces (GeoJSON) pour la carte globale")
def carte_globale(session: Session = Depends(obtenir_session)) -> dict:
    """FeatureCollection GeoJSON de toutes les randonnées.

    Les tracés sont simplifiés par PostGIS (ST_SimplifyPreserveTopology) et ramenés
    en 2D, ce qui allège fortement la réponse pour l'affichage d'ensemble.
    """
    geometrie = func.ST_AsGeoJSON(
        func.ST_Force2D(func.ST_SimplifyPreserveTopology(Randonnee.trace, TOLERANCE_SIMPLIFICATION_DEG)), 6
    )
    lignes = session.execute(
        select(Randonnee.id, Randonnee.nom, Randonnee.date_debut, Randonnee.distance_m,
               Randonnee.denivele_positif_m, geometrie)
    ).all()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": json.loads(geo),
                "properties": {
                    "id": id_rando,
                    "nom": nom,
                    "date_debut": date.isoformat() if date else None,
                    "distance_m": distance,
                    "denivele_positif_m": dplus,
                },
            }
            for id_rando, nom, date, distance, dplus, geo in lignes
        ],
    }


@router.get("/{id_rando}", response_model=RandonneeDetail, responses=REPONSE_404, summary="Détail d'une randonnée")
def detail(id_rando: int, session: Session = Depends(obtenir_session)):
    rando = _obtenir_ou_404(session, id_rando)
    resume = RandonneeResume.model_validate(rando).model_dump()
    return RandonneeDetail(**resume, trace=_trace_geojson(session, id_rando))


@router.get(
    "/{id_rando}/profil",
    response_model=list[PointProfil],
    responses=REPONSE_404,
    summary="Profil altimétrique d'une randonnée",
)
def profil(id_rando: int, session: Session = Depends(obtenir_session)):
    """Distance cumulée, altitude lissée et position, sous-échantillonnés à 500 points au plus.

    Le profil est recalculé depuis le tracé stocké, avec le même lissage que les statistiques.
    """
    rando = _obtenir_ou_404(session, id_rando)
    a_altitude = rando.altitude_max_m is not None
    coordonnees = _trace_geojson(session, id_rando)["coordinates"]
    points = [Point(lat=lat, lon=lon, altitude=alt if a_altitude else None) for lon, lat, alt in coordonnees]
    return calculer_profil(points)


@router.patch("/{id_rando}", response_model=RandonneeResume, responses=REPONSE_404, summary="Renommer une randonnée")
def renommer(id_rando: int, corps: Renommage, session: Session = Depends(obtenir_session)):
    rando = _obtenir_ou_404(session, id_rando)
    rando.nom = corps.nom
    session.commit()
    return rando


@router.delete(
    "/{id_rando}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=REPONSE_404,
    summary="Supprimer une randonnée",
)
def supprimer(id_rando: int, session: Session = Depends(obtenir_session)) -> Response:
    rando = _obtenir_ou_404(session, id_rando)
    session.delete(rando)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
