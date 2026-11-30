// Éléments Leaflet communs aux cartes de l'application.
import L from 'leaflet'

/** Crée une carte Leaflet avec le fond OpenStreetMap dans l'élément donné. */
export function creerCarte(element) {
  const carte = L.map(element, { scrollWheelZoom: true })
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">contributeurs OpenStreetMap</a>',
  }).addTo(carte)
  return carte
}

/** Centre par défaut : Gérardmer, utilisé tant qu'il n'y a rien à afficher. */
export const CENTRE_VOSGES = [48.07, 6.88]
