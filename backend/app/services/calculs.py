"""Calculs sur une trace GPS : distance, lissage de l'altitude, dénivelé, durée, profil.

Toutes les fonctions de ce module sont « pures » : elles ne dépendent ni de la base
ni de FastAPI, ce qui permet de les tester simplement avec pytest.
"""

import math
from dataclasses import dataclass
from datetime import datetime

# Rayon moyen de la Terre (mètres), valeur recommandée par l'UGGI
RAYON_TERRE_M = 6_371_008.8

# Fenêtre du lissage de l'altitude, exprimée en distance (et non en nombre de points)
# pour ne pas dépendre de la fréquence d'enregistrement du GPS.
FENETRE_LISSAGE_M = 50.0

# Seuil d'hystérésis : une variation d'altitude n'est comptée dans le dénivelé
# que lorsqu'elle dépasse ce seuil depuis le dernier point de référence.
SEUIL_DENIVELE_M = 3.0

# Nombre maximal de points renvoyés pour le profil altimétrique (suffisant pour un graphique)
NB_POINTS_PROFIL_MAX = 500


@dataclass(frozen=True)
class Point:
    """Un point de la trace GPS."""

    lat: float
    lon: float
    altitude: float | None = None
    temps: datetime | None = None


@dataclass(frozen=True)
class Statistiques:
    """Statistiques d'une randonnée, calculées à l'import."""

    distance_m: float
    denivele_positif_m: float
    denivele_negatif_m: float
    duree_s: int | None
    altitude_max_m: float | None
    altitude_min_m: float | None
    date_debut: datetime | None
    nb_points: int


def distance_haversine(p1: Point, p2: Point) -> float:
    """Distance en mètres entre deux points, sur une sphère (formule de haversine).

    L'altitude est ignorée (distance « à plat »), comme dans la plupart des outils
    de randonnée : l'écart reste négligeable sur des pentes de randonnée.
    """
    phi1, phi2 = math.radians(p1.lat), math.radians(p2.lat)
    dphi = phi2 - phi1
    dlambda = math.radians(p2.lon - p1.lon)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * RAYON_TERRE_M * math.asin(math.sqrt(a))


def distances_cumulees(points: list[Point]) -> list[float]:
    """Distance parcourue (m) depuis le départ, pour chaque point."""
    if not points:
        return []
    cumul = [0.0]
    for precedent, courant in zip(points, points[1:]):
        cumul.append(cumul[-1] + distance_haversine(precedent, courant))
    return cumul


def lisser_altitudes(
    distances: list[float], altitudes: list[float], fenetre_m: float = FENETRE_LISSAGE_M
) -> list[float]:
    """Moyenne glissante de l'altitude sur une fenêtre centrée de `fenetre_m` mètres.

    Pour chaque point, on fait la moyenne des altitudes des points situés à moins de
    `fenetre_m / 2` (en distance parcourue). Deux indices glissants (début et fin de
    fenêtre) et une somme courante donnent une complexité linéaire O(n).
    """
    n = len(altitudes)
    if n != len(distances):
        raise ValueError("distances et altitudes doivent avoir la même longueur")
    demi = fenetre_m / 2
    lissees = []
    debut = fin = 0  # la fenêtre courante couvre les indices [debut, fin[
    somme = 0.0
    for i in range(n):
        # On agrandit la fenêtre vers l'avant...
        while fin < n and distances[fin] - distances[i] <= demi:
            somme += altitudes[fin]
            fin += 1
        # ... et on la réduit par l'arrière
        while distances[i] - distances[debut] > demi:
            somme -= altitudes[debut]
            debut += 1
        lissees.append(somme / (fin - debut))
    return lissees


def calculer_denivele(altitudes: list[float], seuil_m: float = SEUIL_DENIVELE_M) -> tuple[float, float]:
    """Dénivelés positif et négatif (m) avec un seuil d'hystérésis.

    On garde une altitude de référence ; tant que l'altitude courante reste à moins de
    `seuil_m` de cette référence, on considère que c'est du bruit. Dès que l'écart
    dépasse le seuil, il est comptabilisé et la référence est mise à jour.
    """
    if not altitudes:
        return 0.0, 0.0
    positif = negatif = 0.0
    reference = altitudes[0]
    for altitude in altitudes[1:]:
        ecart = altitude - reference
        if ecart >= seuil_m:
            positif += ecart
            reference = altitude
        elif ecart <= -seuil_m:
            negatif -= ecart
            reference = altitude
    return positif, negatif


def calculer_duree(points: list[Point]) -> int | None:
    """Durée totale en secondes entre le premier et le dernier point horodaté."""
    temps = [p.temps for p in points if p.temps is not None]
    if len(temps) < 2:
        return None
    return round((max(temps) - min(temps)).total_seconds())


def _altitudes_lissees(points: list[Point], distances: list[float]) -> list[float] | None:
    """Altitudes lissées, ou None si la trace ne contient aucune altitude."""
    if any(p.altitude is None for p in points):
        return None
    return lisser_altitudes(distances, [p.altitude for p in points])


def calculer_statistiques(points: list[Point]) -> Statistiques:
    """Calcule toutes les statistiques d'une trace.

    Le dénivelé et les altitudes extrêmes sont calculés sur l'altitude lissée,
    pour ne pas compter les pics de bruit du GPS.
    """
    if len(points) < 2:
        raise ValueError("une trace doit contenir au moins 2 points")
    distances = distances_cumulees(points)
    lissees = _altitudes_lissees(points, distances)
    if lissees is None:
        positif = negatif = 0.0
        alt_max = alt_min = None
    else:
        positif, negatif = calculer_denivele(lissees)
        alt_max, alt_min = max(lissees), min(lissees)
    temps = [p.temps for p in points if p.temps is not None]
    return Statistiques(
        distance_m=distances[-1],
        denivele_positif_m=positif,
        denivele_negatif_m=negatif,
        duree_s=calculer_duree(points),
        altitude_max_m=alt_max,
        altitude_min_m=alt_min,
        date_debut=min(temps) if temps else None,
        nb_points=len(points),
    )


def indices_echantillonnes(n: int, nb_max: int) -> list[int]:
    """Indices régulièrement espacés (au plus `nb_max`), incluant le premier et le dernier."""
    if n <= nb_max:
        return list(range(n))
    pas = (n - 1) / (nb_max - 1)
    return sorted({round(k * pas) for k in range(nb_max)})


def calculer_profil(points: list[Point], nb_max: int = NB_POINTS_PROFIL_MAX) -> list[dict]:
    """Profil altimétrique : distance cumulée, altitude lissée et position de chaque point.

    Le lissage est fait sur tous les points, puis le résultat est sous-échantillonné
    à `nb_max` points pour alléger le graphique.
    """
    if not points:
        return []
    distances = distances_cumulees(points)
    lissees = _altitudes_lissees(points, distances)
    return [
        {
            "distance_m": round(distances[i], 1),
            "altitude_m": None if lissees is None else round(lissees[i], 1),
            "lat": points[i].lat,
            "lon": points[i].lon,
        }
        for i in indices_echantillonnes(len(points), nb_max)
    ]
