"""Tests des calculs de distance, lissage, dénivelé et durée sur des traces synthétiques."""

import math
import random
from datetime import datetime, timedelta, timezone

import pytest

from app.services.calculs import (
    Point,
    calculer_denivele,
    calculer_duree,
    calculer_profil,
    calculer_statistiques,
    distance_haversine,
    distances_cumulees,
    indices_echantillonnes,
    lisser_altitudes,
)

# Longueur d'un degré de latitude sur la sphère utilisée (≈ 111,195 km)
METRES_PAR_DEGRE = math.pi * 6_371_008.8 / 180


def trace_nord(altitudes: list[float], pas_m: float = 10.0) -> list[Point]:
    """Trace rectiligne vers le nord depuis Gérardmer, un point tous les `pas_m` mètres."""
    return [
        Point(lat=48.07 + i * pas_m / METRES_PAR_DEGRE, lon=6.87, altitude=alt)
        for i, alt in enumerate(altitudes)
    ]


# --- Distance ---------------------------------------------------------------


def test_haversine_un_degre_de_latitude():
    assert distance_haversine(Point(48, 6.87), Point(49, 6.87)) == pytest.approx(METRES_PAR_DEGRE)


def test_haversine_points_identiques():
    assert distance_haversine(Point(48.07, 6.87), Point(48.07, 6.87)) == 0


def test_haversine_ignore_l_altitude():
    sans = distance_haversine(Point(48, 6.87), Point(48.001, 6.87))
    avec = distance_haversine(Point(48, 6.87, 500), Point(48.001, 6.87, 900))
    assert sans == avec


def test_distances_cumulees_ligne_droite():
    points = trace_nord([0.0] * 101, pas_m=10)
    cumul = distances_cumulees(points)
    assert cumul[0] == 0
    assert cumul[-1] == pytest.approx(1000, rel=1e-6)
    assert all(a <= b for a, b in zip(cumul, cumul[1:]))


# --- Lissage ----------------------------------------------------------------


def test_lissage_altitude_constante_inchangee():
    distances = [i * 10.0 for i in range(20)]
    assert lisser_altitudes(distances, [700.0] * 20) == pytest.approx([700.0] * 20)


def test_lissage_pente_reguliere_inchangee_hors_bords():
    # Sur une pente linéaire, une moyenne centrée ne modifie pas l'altitude
    distances = [i * 10.0 for i in range(100)]
    altitudes = [600 + d * 0.1 for d in distances]
    lissees = lisser_altitudes(distances, altitudes, fenetre_m=50)
    assert lissees[10:-10] == pytest.approx(altitudes[10:-10])


def test_lissage_attenue_un_pic_isole():
    distances = [i * 10.0 for i in range(21)]
    altitudes = [700.0] * 21
    altitudes[10] = 760.0  # pic de bruit de 60 m sur un seul point
    lissees = lisser_altitudes(distances, altitudes, fenetre_m=50)
    # Fenêtre de 50 m = 6 points (±25 m) → le pic est divisé par 5 ou 6
    assert max(lissees) < 715


def test_lissage_longueurs_differentes():
    with pytest.raises(ValueError):
        lisser_altitudes([0.0, 1.0], [1.0])


# --- Dénivelé ---------------------------------------------------------------


def test_denivele_montee_simple():
    assert calculer_denivele([600, 610, 620, 650]) == (50, 0)


def test_denivele_ignore_les_oscillations_sous_le_seuil():
    assert calculer_denivele([700, 702, 699, 701, 700, 702], seuil_m=3) == (0, 0)


def test_denivele_montee_puis_descente():
    assert calculer_denivele([600, 700, 650]) == (100, 50)


def test_denivele_liste_vide():
    assert calculer_denivele([]) == (0, 0)


def test_statistiques_montee_reguliere():
    # 2 km de montée régulière de 600 à 800 m
    altitudes = [600 + i for i in range(201)]
    stats = calculer_statistiques(trace_nord(altitudes, pas_m=10))
    assert stats.distance_m == pytest.approx(2000, rel=1e-6)
    # Le lissage « rabote » légèrement les extrémités : on tolère quelques mètres
    assert stats.denivele_positif_m == pytest.approx(200, abs=6)
    assert stats.denivele_negatif_m == 0


def test_statistiques_plat_bruite():
    """Sur un terrain plat avec un bruit GPS de ±3 m, le dénivelé doit rester quasi nul."""
    hasard = random.Random(42)
    altitudes = [660 + hasard.uniform(-3, 3) for _ in range(500)]

    # Sans lissage ni seuil, le bruit produit un dénivelé important et faux
    brut_positif, _ = calculer_denivele(altitudes, seuil_m=0)
    assert brut_positif > 300

    stats = calculer_statistiques(trace_nord(altitudes, pas_m=5))
    assert stats.denivele_positif_m < 5
    assert stats.denivele_negatif_m < 5


def test_statistiques_aller_retour_symetrique():
    hasard = random.Random(7)
    aller = [600 + i * 0.8 + hasard.uniform(-2, 2) for i in range(250)]
    stats = calculer_statistiques(trace_nord(aller + aller[::-1], pas_m=8))
    assert stats.denivele_positif_m == pytest.approx(200, abs=10)
    assert stats.denivele_positif_m == pytest.approx(stats.denivele_negatif_m, abs=5)


def test_statistiques_sans_altitude():
    points = [Point(48.07, 6.87), Point(48.08, 6.87)]
    stats = calculer_statistiques(points)
    assert stats.denivele_positif_m == 0
    assert stats.altitude_max_m is None


def test_statistiques_refuse_moins_de_deux_points():
    with pytest.raises(ValueError):
        calculer_statistiques([Point(48.07, 6.87)])


# --- Durée ------------------------------------------------------------------


def test_duree_et_date_debut():
    depart = datetime(2026, 7, 14, 9, 0, tzinfo=timezone.utc)
    points = [
        Point(48.07, 6.87, 660, depart),
        Point(48.08, 6.87, 670, depart + timedelta(hours=1)),
        Point(48.09, 6.87, 680, depart + timedelta(hours=2, minutes=30)),
    ]
    assert calculer_duree(points) == 9000
    assert calculer_statistiques(points).date_debut == depart


def test_duree_sans_horodatage():
    assert calculer_duree([Point(48.07, 6.87), Point(48.08, 6.87)]) is None


# --- Profil -----------------------------------------------------------------


def test_echantillonnage_garde_premier_et_dernier():
    indices = indices_echantillonnes(10_000, 500)
    assert len(indices) == 500
    assert indices[0] == 0 and indices[-1] == 9_999


def test_echantillonnage_trace_courte_complete():
    assert indices_echantillonnes(5, 500) == [0, 1, 2, 3, 4]


def test_profil_sous_echantillonne():
    points = trace_nord([600 + i * 0.1 for i in range(2000)], pas_m=5)
    profil = calculer_profil(points, nb_max=500)
    assert len(profil) == 500
    assert profil[0]["distance_m"] == 0
    assert profil[-1]["distance_m"] == pytest.approx(9995, abs=1)
    assert set(profil[0]) == {"distance_m", "altitude_m", "lat", "lon"}
