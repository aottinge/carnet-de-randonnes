<script setup>
// Carte d'une randonnée : tracé, départ/arrivée et point survolé sur le profil.
import L from 'leaflet'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { creerCarte } from '../utils/carte'

const props = defineProps({
  // Tracé GeoJSON (LineString de coordonnées [lon, lat, altitude])
  trace: { type: Object, required: true },
  // Point à mettre en évidence ({ lat, lon }) ou null
  pointSurvole: { type: Object, default: null },
})

const conteneur = ref(null)
// Les objets Leaflet ne sont volontairement pas réactifs (pas de ref) :
// les proxys de Vue perturberaient leur fonctionnement interne.
let carte = null
let marqueurSurvol = null

onMounted(() => {
  carte = creerCarte(conteneur.value)
  const ligne = L.geoJSON(props.trace, { style: { color: '#c2410c', weight: 4, opacity: 0.9 } }).addTo(carte)
  carte.fitBounds(ligne.getBounds(), { padding: [20, 20] })

  // Départ (vert) et arrivée (rouge) : des cercles évitent les soucis d'icônes Leaflet avec Vite
  const coords = props.trace.coordinates
  const [lonD, latD] = coords[0]
  const [lonA, latA] = coords[coords.length - 1]
  const style = { radius: 7, weight: 2, color: '#fff', fillOpacity: 1 }
  L.circleMarker([latA, lonA], { ...style, fillColor: '#b42318' }).bindTooltip('Arrivée').addTo(carte)
  L.circleMarker([latD, lonD], { ...style, fillColor: '#15803d' }).bindTooltip('Départ').addTo(carte)

  marqueurSurvol = L.circleMarker([latD, lonD], {
    radius: 8, weight: 3, color: '#fff', fillColor: '#2b6cb0', fillOpacity: 1, interactive: false,
  })
})

// Déplacement du marqueur quand l'utilisateur survole le profil altimétrique
watch(
  () => props.pointSurvole,
  (point) => {
    if (!carte) return
    if (point) {
      marqueurSurvol.setLatLng([point.lat, point.lon])
      if (!carte.hasLayer(marqueurSurvol)) marqueurSurvol.addTo(carte)
    } else {
      marqueurSurvol.remove()
    }
  },
)

onBeforeUnmount(() => carte?.remove())
</script>

<template>
  <div ref="conteneur" class="carte"></div>
</template>

<style scoped>
.carte { height: 420px; border-radius: var(--rayon); border: 1px solid var(--bordure); z-index: 0; }
</style>
