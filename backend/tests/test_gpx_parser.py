"""Tests du parsing GPX."""

import pytest

from app.services.gpx_parser import GpxInvalide, parser_gpx

ENTETE = '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="tests" xmlns="http://www.topografix.com/GPX/1/1">'


def test_trace_simple_avec_temps():
    gpx = f"""{ENTETE}
      <trk><name>Tour du lac</name><trkseg>
        <trkpt lat="48.070" lon="6.870"><ele>660</ele><time>2026-07-14T09:00:00Z</time></trkpt>
        <trkpt lat="48.071" lon="6.871"><ele>665</ele><time>2026-07-14T09:01:00Z</time></trkpt>
      </trkseg></trk></gpx>"""
    trace = parser_gpx(gpx)
    assert trace.nom == "Tour du lac"
    assert len(trace.points) == 2
    assert trace.points[0].altitude == 660
    assert trace.points[1].temps.minute == 1


def test_segments_concatenes_et_accepte_les_octets():
    gpx = f"""{ENTETE}
      <trk><trkseg>
        <trkpt lat="48.0" lon="6.8"><ele>600</ele></trkpt>
        <trkpt lat="48.1" lon="6.8"><ele>610</ele></trkpt>
      </trkseg><trkseg>
        <trkpt lat="48.2" lon="6.8"><ele>620</ele></trkpt>
      </trkseg></trk></gpx>"""
    trace = parser_gpx(gpx.encode("utf-8"))
    assert [p.lat for p in trace.points] == [48.0, 48.1, 48.2]
    assert trace.nom is None


def test_altitudes_manquantes_interpolees():
    gpx = f"""{ENTETE}
      <trk><trkseg>
        <trkpt lat="48.0" lon="6.8"></trkpt>
        <trkpt lat="48.1" lon="6.8"><ele>600</ele></trkpt>
        <trkpt lat="48.2" lon="6.8"></trkpt>
        <trkpt lat="48.3" lon="6.8"><ele>620</ele></trkpt>
        <trkpt lat="48.4" lon="6.8"></trkpt>
      </trkseg></trk></gpx>"""
    altitudes = [p.altitude for p in parser_gpx(gpx).points]
    assert altitudes == [600, 600, 610, 620, 620]


def test_sans_aucune_altitude():
    gpx = f"""{ENTETE}
      <trk><trkseg>
        <trkpt lat="48.0" lon="6.8"/><trkpt lat="48.1" lon="6.8"/>
      </trkseg></trk></gpx>"""
    assert all(p.altitude is None for p in parser_gpx(gpx).points)


def test_itineraire_rte_si_pas_de_trace():
    gpx = f"""{ENTETE}
      <rte><name>Itinéraire</name>
        <rtept lat="48.0" lon="6.8"/><rtept lat="48.1" lon="6.8"/>
      </rte></gpx>"""
    assert len(parser_gpx(gpx).points) == 2


def test_nom_du_fichier_metadata():
    gpx = f"""{ENTETE}<metadata><name>  Longemer  </name></metadata>
      <trk><trkseg><trkpt lat="48.0" lon="6.8"/><trkpt lat="48.1" lon="6.8"/></trkseg></trk></gpx>"""
    assert parser_gpx(gpx).nom == "Longemer"


@pytest.mark.parametrize(
    "contenu",
    [
        "ceci n'est pas du XML",
        f"{ENTETE}</gpx>",
        f'{ENTETE}<trk><trkseg><trkpt lat="48" lon="6.8"/></trkseg></trk></gpx>',
        b"\xff\xfe\x00 binaire",
    ],
    ids=["texte", "vide", "un-seul-point", "pas-utf8"],
)
def test_gpx_invalides(contenu):
    with pytest.raises(GpxInvalide):
        parser_gpx(contenu)
