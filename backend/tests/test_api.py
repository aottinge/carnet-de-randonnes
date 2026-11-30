"""Tests de l'API REST (base PostGIS de test)."""

import math
from datetime import datetime, timedelta

import pytest

METRES_PAR_DEGRE = math.pi * 6_371_008.8 / 180


def gpx_ligne(nom: str = "Rando test", nb_points: int = 101, horodate: bool = True) -> bytes:
    """GPX synthétique : 1 km vers le nord en montant de 100 m, un point toutes les 36 s."""
    points = []
    for i in range(nb_points):
        lat = 48.07 + i * 10 / METRES_PAR_DEGRE
        instant = datetime(2026, 7, 14, 9) + timedelta(seconds=36 * i)
        temps = f"<time>{instant.isoformat()}Z</time>" if horodate else ""
        points.append(f'<trkpt lat="{lat:.7f}" lon="6.87"><ele>{600 + i}</ele>{temps}</trkpt>')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<gpx version="1.1" creator="tests" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>{nom}</name><trkseg>{''.join(points)}</trkseg></trk></gpx>"
    ).encode()


def importer(client, contenu: bytes, nom_fichier: str = "test.gpx"):
    return client.post("/api/randonnees", files={"fichier": (nom_fichier, contenu, "application/gpx+xml")})


def test_import_calcule_les_statistiques(client):
    reponse = importer(client, gpx_ligne())
    assert reponse.status_code == 201
    rando = reponse.json()
    assert rando["nom"] == "Rando test"
    assert rando["distance_m"] == pytest.approx(1000, rel=1e-3)
    assert rando["denivele_positif_m"] == pytest.approx(100, abs=5)
    assert rando["denivele_negatif_m"] == 0
    assert rando["duree_s"] == 3600
    assert rando["date_debut"].startswith("2026-07-14T09:00:00")
    assert rando["nb_points"] == 101


def test_distance_coherente_avec_postgis(client, url_test):
    """La distance calculée en Python doit correspondre à ST_Length sur le géoïde (à 0,5 % près)."""
    from sqlalchemy import create_engine, text

    importer(client, gpx_ligne())
    with create_engine(url_test).connect() as connexion:
        longueur_postgis = connexion.scalar(text("SELECT ST_Length(trace::geography) FROM randonnee"))
    assert client.get("/api/randonnees").json()[0]["distance_m"] == pytest.approx(longueur_postgis, rel=5e-3)


def test_import_nom_du_fichier_par_defaut(client):
    contenu = gpx_ligne().replace(b"<name>Rando test</name>", b"")
    assert importer(client, contenu, "lac-de-longemer.gpx").json()["nom"] == "lac-de-longemer"


def test_import_doublon_refuse(client):
    assert importer(client, gpx_ligne()).status_code == 201
    reponse = importer(client, gpx_ligne())
    assert reponse.status_code == 409
    assert "déjà été importé" in reponse.json()["detail"]


def test_import_gpx_invalide(client):
    reponse = importer(client, b"pas du gpx")
    assert reponse.status_code == 422
    assert "GPX" in reponse.json()["detail"]


def test_liste_sans_trace_et_triee_par_date(client):
    importer(client, gpx_ligne("Ancienne").replace(b"2026-07-14", b"2025-05-01"))
    importer(client, gpx_ligne("Récente"))
    importer(client, gpx_ligne("Sans date", horodate=False))
    randos = client.get("/api/randonnees").json()
    assert [r["nom"] for r in randos] == ["Récente", "Ancienne", "Sans date"]
    assert "trace" not in randos[0]


def test_detail_avec_trace_geojson(client):
    id_rando = importer(client, gpx_ligne()).json()["id"]
    rando = client.get(f"/api/randonnees/{id_rando}").json()
    assert rando["trace"]["type"] == "LineString"
    lon, lat, altitude = rando["trace"]["coordinates"][0]
    assert (lon, lat, altitude) == (6.87, 48.07, 600)


def test_profil(client):
    id_rando = importer(client, gpx_ligne()).json()["id"]
    profil = client.get(f"/api/randonnees/{id_rando}/profil").json()
    assert len(profil) == 101
    assert profil[0]["distance_m"] == 0
    assert profil[-1]["distance_m"] == pytest.approx(1000, rel=1e-3)
    assert profil[50]["altitude_m"] == pytest.approx(650)


def test_carte_globale(client):
    importer(client, gpx_ligne("A"))
    importer(client, gpx_ligne("B").replace(b'lon="6.87"', b'lon="6.88"'))
    collection = client.get("/api/randonnees/geojson").json()
    assert collection["type"] == "FeatureCollection"
    assert {f["properties"]["nom"] for f in collection["features"]} == {"A", "B"}
    geometrie = collection["features"][0]["geometry"]
    # Ligne droite : la simplification ne garde que les extrémités, en 2D
    assert geometrie["type"] == "LineString"
    assert len(geometrie["coordinates"]) == 2
    assert len(geometrie["coordinates"][0]) == 2


def test_renommer(client):
    id_rando = importer(client, gpx_ligne()).json()["id"]
    reponse = client.patch(f"/api/randonnees/{id_rando}", json={"nom": "  Tour du lac  "})
    assert reponse.status_code == 200
    assert reponse.json()["nom"] == "Tour du lac"
    assert client.patch(f"/api/randonnees/{id_rando}", json={"nom": "   "}).status_code == 422


def test_supprimer(client):
    id_rando = importer(client, gpx_ligne()).json()["id"]
    assert client.delete(f"/api/randonnees/{id_rando}").status_code == 204
    assert client.get(f"/api/randonnees/{id_rando}").status_code == 404
    assert client.delete(f"/api/randonnees/{id_rando}").status_code == 404


@pytest.mark.parametrize("route", ["", "/profil"])
def test_randonnee_inexistante(client, route):
    reponse = client.get(f"/api/randonnees/999{route}")
    assert reponse.status_code == 404
    assert reponse.json() == {"detail": "Randonnée introuvable"}
