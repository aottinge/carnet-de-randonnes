"""Génère les fichiers GPX de DÉMONSTRATION du dossier donnees-demo/.

⚠️ Ces traces sont FICTIVES : ce sont des boucles approximatives (ellipses déformées)
placées autour des lacs de Gérardmer, Longemer et Retournemer. Elles ne suivent pas
les sentiers réels et ne doivent pas servir à préparer une vraie randonnée.

Un bruit volontaire est ajouté sur la position (±2 m) et surtout sur l'altitude (±3 m),
comme sur un vrai GPS : cela permet de constater l'effet du lissage sur le dénivelé.

Utilisation (Python 3, bibliothèque standard uniquement) :
    python scripts/generer_donnees_demo.py
"""

import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

DOSSIER_SORTIE = Path(__file__).resolve().parent.parent / "donnees-demo"
METRES_PAR_DEGRE_LAT = 111_195.0
PAS_M = 8.0  # un point tous les 8 m environ
VITESSE_KMH = 4.2

AVERTISSEMENT = (
    "DONNÉES DE DÉMONSTRATION — trace fictive générée par scripts/generer_donnees_demo.py. "
    "Elle ne suit pas les sentiers réels : ne pas l'utiliser pour randonner."
)


@dataclass
class Boucle:
    """Boucle autour d'un lac, décrite comme une ellipse légèrement déformée."""

    centre_lat: float
    centre_lon: float
    demi_grand_axe_m: float
    demi_petit_axe_m: float
    azimut_deg: float  # orientation du grand axe (0 = nord, 90 = est)
    altitude_m: float  # altitude du lac


def vers_latlon(lat0: float, lon0: float, est_m: float, nord_m: float) -> tuple[float, float]:
    """Décale un point de quelques mètres vers l'est et le nord (approximation locale plane)."""
    lat = lat0 + nord_m / METRES_PAR_DEGRE_LAT
    lon = lon0 + est_m / (METRES_PAR_DEGRE_LAT * math.cos(math.radians(lat0)))
    return lat, lon


def points_boucle(b: Boucle, hasard: random.Random, angle_depart_deg: float = 0) -> list[tuple[float, float, float]]:
    """Points (lat, lon, altitude) d'une boucle, avec un relief doux le long des rives."""
    perimetre = math.pi * (3 * (b.demi_grand_axe_m + b.demi_petit_axe_m)
                           - math.sqrt((3 * b.demi_grand_axe_m + b.demi_petit_axe_m)
                                       * (b.demi_grand_axe_m + 3 * b.demi_petit_axe_m)))
    nb = int(perimetre / PAS_M)
    az = math.radians(b.azimut_deg)
    # Déformations et relief : sommes de sinusoïdes de phases aléatoires
    phases = [hasard.uniform(0, 2 * math.pi) for _ in range(6)]
    points = []
    for i in range(nb + 1):
        t = math.radians(angle_depart_deg) + 2 * math.pi * i / nb
        deformation = 1 + 0.06 * math.sin(3 * t + phases[0]) + 0.04 * math.sin(5 * t + phases[1])
        u = b.demi_grand_axe_m * math.cos(t) * deformation  # le long du grand axe
        v = b.demi_petit_axe_m * math.sin(t) * deformation  # perpendiculaire
        est = u * math.sin(az) + v * math.cos(az)
        nord = u * math.cos(az) - v * math.sin(az)
        relief = 6 + 5 * math.sin(2 * t + phases[2]) + 4 * math.sin(7 * t + phases[3])
        lat, lon = vers_latlon(b.centre_lat, b.centre_lon, est, nord)
        points.append((lat, lon, b.altitude_m + max(relief, 0)))
    return points


def points_montee(depart: tuple[float, float, float], azimut_deg: float, longueur_m: float,
                  denivele_m: float) -> list[tuple[float, float, float]]:
    """Aller-retour en lacets : montée régulière vers un point de vue, puis retour."""
    nb = int(longueur_m / PAS_M)
    az = math.radians(azimut_deg)
    aller = []
    for i in range(nb + 1):
        s = i / nb
        lacet = 60 * math.sin(s * 6 * math.pi)  # lacets de ±60 m
        avance = s * longueur_m * 0.55
        est = avance * math.sin(az) + lacet * math.cos(az)
        nord = avance * math.cos(az) - lacet * math.sin(az)
        lat, lon = vers_latlon(depart[0], depart[1], est, nord)
        # Pente plus raide au milieu (profil en S)
        aller.append((lat, lon, depart[2] + denivele_m * (1 - math.cos(math.pi * s)) / 2))
    return aller + aller[-2::-1]


def bruiter(points: list[tuple[float, float, float]], hasard: random.Random) -> list[tuple[float, float, float]]:
    """Ajoute un bruit GPS réaliste : ±2 m en position, ±3 m en altitude."""
    resultat = []
    for lat, lon, alt in points:
        lat2, lon2 = vers_latlon(lat, lon, hasard.uniform(-2, 2), hasard.uniform(-2, 2))
        resultat.append((lat2, lon2, alt + hasard.uniform(-3, 3)))
    return resultat


def ecrire_gpx(nom_fichier: str, nom: str, points: list[tuple[float, float, float]], depart: datetime) -> None:
    secondes_par_point = PAS_M / (VITESSE_KMH / 3.6)
    lignes = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx version="1.1" creator="carnet-randos — generer_donnees_demo.py" '
        'xmlns="http://www.topografix.com/GPX/1/1">',
        f"  <metadata><name>{escape(nom)}</name><desc>{escape(AVERTISSEMENT)}</desc></metadata>",
        f"  <trk><name>{escape(nom)}</name><desc>{escape(AVERTISSEMENT)}</desc><trkseg>",
    ]
    for i, (lat, lon, alt) in enumerate(points):
        instant = (depart + timedelta(seconds=round(i * secondes_par_point))).strftime("%Y-%m-%dT%H:%M:%SZ")
        lignes.append(f'    <trkpt lat="{lat:.6f}" lon="{lon:.6f}"><ele>{alt:.1f}</ele><time>{instant}</time></trkpt>')
    lignes += ["  </trkseg></trk>", "</gpx>", ""]
    (DOSSIER_SORTIE / nom_fichier).write_text("\n".join(lignes), encoding="utf-8")
    print(f"{nom_fichier} : {len(points)} points")


def main() -> None:
    hasard = random.Random(2026)  # graine fixe : les fichiers générés sont reproductibles
    DOSSIER_SORTIE.mkdir(exist_ok=True)

    # 1. Tour du lac de Gérardmer (~660 m), quasi plat : idéal pour voir l'effet du lissage
    gerardmer = Boucle(48.0705, 6.8515, 1200, 400, 70, 660)
    ecrire_gpx("demo-tour-lac-gerardmer.gpx", "[DÉMO] Tour du lac de Gérardmer",
               bruiter(points_boucle(gerardmer, hasard, angle_depart_deg=0), hasard),
               datetime(2026, 6, 14, 8, 30, tzinfo=timezone.utc))

    # 2. Tour du lac de Longemer (~736 m)
    longemer = Boucle(48.0713, 6.9510, 1070, 280, 145, 736)
    ecrire_gpx("demo-tour-lac-longemer.gpx", "[DÉMO] Tour du lac de Longemer",
               bruiter(points_boucle(longemer, hasard, angle_depart_deg=180), hasard),
               datetime(2026, 7, 5, 7, 45, tzinfo=timezone.utc))

    # 3. Lac de Retournemer (~776 m) + montée fictive vers un point de vue (~+220 m)
    retournemer = Boucle(48.0576, 6.9844, 300, 180, 135, 776)
    boucle = points_boucle(retournemer, hasard, angle_depart_deg=90)
    montee = points_montee(boucle[-1], azimut_deg=210, longueur_m=2600, denivele_m=220)
    ecrire_gpx("demo-retournemer-point-de-vue.gpx", "[DÉMO] Retournemer et montée au point de vue",
               bruiter(boucle + montee[1:], hasard),
               datetime(2026, 8, 22, 9, 0, tzinfo=timezone.utc))


if __name__ == "__main__":
    main()
