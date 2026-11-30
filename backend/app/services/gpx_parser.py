"""Lecture d'un fichier GPX avec gpxpy et conversion en liste de points."""

from dataclasses import dataclass

import gpxpy
import gpxpy.gpx

from app.services.calculs import Point


class GpxInvalide(ValueError):
    """Le fichier n'est pas un GPX exploitable (XML invalide, trace vide...)."""


@dataclass(frozen=True)
class TraceGpx:
    """Résultat du parsing : le nom trouvé dans le fichier (s'il existe) et les points."""

    nom: str | None
    points: list[Point]


def _completer_altitudes(points: list[Point]) -> list[Point]:
    """Complète les altitudes manquantes par interpolation linéaire entre voisins.

    Si aucun point n'a d'altitude, la trace est renvoyée telle quelle (altitudes à None).
    Aux extrémités, on recopie l'altitude connue la plus proche.
    """
    connus = [i for i, p in enumerate(points) if p.altitude is not None]
    if not connus or len(connus) == len(points):
        return points
    altitudes = [p.altitude for p in points]
    for i in range(len(points)):
        if altitudes[i] is not None:
            continue
        avant = max((k for k in connus if k < i), default=None)
        apres = min((k for k in connus if k > i), default=None)
        if avant is None:
            altitudes[i] = altitudes[apres]
        elif apres is None:
            altitudes[i] = altitudes[avant]
        else:
            t = (i - avant) / (apres - avant)
            altitudes[i] = altitudes[avant] + t * (altitudes[apres] - altitudes[avant])
    return [Point(p.lat, p.lon, alt, p.temps) for p, alt in zip(points, altitudes)]


def parser_gpx(contenu: str | bytes) -> TraceGpx:
    """Parse un GPX et renvoie ses points.

    - Tous les segments de toutes les traces (<trk>) sont concaténés dans l'ordre.
    - À défaut de trace, on utilise les itinéraires (<rte>).
    - Lève GpxInvalide si le fichier est illisible ou contient moins de 2 points.
    """
    if isinstance(contenu, bytes):
        try:
            contenu = contenu.decode("utf-8-sig")  # -sig : ignore un éventuel BOM
        except UnicodeDecodeError as erreur:
            raise GpxInvalide("le fichier n'est pas encodé en UTF-8") from erreur
    try:
        gpx = gpxpy.parse(contenu)
    except gpxpy.gpx.GPXException as erreur:
        raise GpxInvalide(f"GPX illisible : {erreur}") from erreur

    bruts = [pt for trace in gpx.tracks for segment in trace.segments for pt in segment.points]
    if not bruts:
        bruts = [pt for route in gpx.routes for pt in route.points]
    if len(bruts) < 2:
        raise GpxInvalide("la trace doit contenir au moins 2 points")

    points = [Point(pt.latitude, pt.longitude, pt.elevation, pt.time) for pt in bruts]

    nom = next((t.name for t in gpx.tracks if t.name), None) or gpx.name
    return TraceGpx(nom=nom.strip() if nom else None, points=_completer_altitudes(points))
