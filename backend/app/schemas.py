"""Schémas Pydantic : format des données échangées par l'API (et documentation Swagger)."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RandonneeResume(BaseModel):
    """Une randonnée telle qu'affichée dans la liste (sans le tracé)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nom: str
    date_debut: datetime | None = Field(description="Date et heure du premier point horodaté")
    distance_m: float
    denivele_positif_m: float
    denivele_negatif_m: float
    duree_s: int | None = Field(description="Durée totale en secondes (null si le GPX n'est pas horodaté)")
    altitude_max_m: float | None
    altitude_min_m: float | None
    nb_points: int
    nom_fichier: str
    cree_le: datetime


class RandonneeDetail(RandonneeResume):
    """Une randonnée avec son tracé au format GeoJSON (LineString [lon, lat, altitude])."""

    trace: dict[str, Any]


class PointProfil(BaseModel):
    """Un point du profil altimétrique."""

    distance_m: float = Field(description="Distance parcourue depuis le départ")
    altitude_m: float | None = Field(description="Altitude lissée (null si le GPX n'a pas d'altitude)")
    lat: float
    lon: float


class Renommage(BaseModel):
    """Corps de la requête de renommage."""

    nom: str = Field(min_length=1, max_length=200, examples=["Tour du lac de Longemer"])

    @field_validator("nom")
    @classmethod
    def nom_non_vide(cls, valeur: str) -> str:
        valeur = valeur.strip()
        if not valeur:
            raise ValueError("le nom ne peut pas être vide")
        return valeur


class Erreur(BaseModel):
    """Format des erreurs renvoyées par l'API."""

    detail: str
