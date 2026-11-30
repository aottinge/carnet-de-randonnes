<script setup>
// Carte globale : toutes les randonnées sur une même carte, cliquables.
import L from 'leaflet'
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { obtenirCarteGlobale } from '../api/randonnees'
import { CENTRE_VOSGES, creerCarte } from '../utils/carte'
import { formaterAltitude, formaterDate, formaterDistance } from '../utils/format'

const router = useRouter()
const conteneur = ref(null)
const nbRandonnees = ref(null)
const erreur = ref(null)
let carte = null

// Une couleur par randonnée, pour distinguer les traces qui se croisent
const COULEURS = ['#c2410c', '#2b6cb0', '#7e22ce', '#15803d', '#be185d', '#a16207', '#0e7490']

function contenuInfobulle({ nom, date_debut, distance_m, denivele_positif_m }) {
  const element = document.createElement('div')
  const titre = document.createElement('strong')
  titre.textContent = nom // textContent : le nom saisi n'est jamais interprété comme du HTML
  element.append(titre, document.createElement('br'),
    `${formaterDate(date_debut)} · ${formaterDistance(distance_m)} · D+ ${formaterAltitude(denivele_positif_m)}`)
  return element
}

onMounted(async () => {
  carte = creerCarte(conteneur.value).setView(CENTRE_VOSGES, 12)
  try {
    const collection = await obtenirCarteGlobale()
    nbRandonnees.value = collection.features.length
    if (!collection.features.length) return

    let index = 0
    const couche = L.geoJSON(collection, {
      style: () => ({ color: COULEURS[index++ % COULEURS.length], weight: 4, opacity: 0.85 }),
      onEachFeature: (feature, ligne) => {
        ligne.bindTooltip(contenuInfobulle(feature.properties), { sticky: true })
        ligne.on('mouseover', () => ligne.setStyle({ weight: 7 }))
        ligne.on('mouseout', () => ligne.setStyle({ weight: 4 }))
        ligne.on('click', () => router.push({ name: 'randonnee', params: { id: feature.properties.id } }))
      },
    }).addTo(carte)
    carte.fitBounds(couche.getBounds(), { padding: [30, 30] })
  } catch (e) {
    erreur.value = `Impossible de charger les traces : ${e.message}`
  }
})

onBeforeUnmount(() => carte?.remove())
</script>

<template>
  <h1>Carte globale</h1>
  <p v-if="erreur" class="message-erreur">{{ erreur }}</p>
  <p v-else-if="nbRandonnees === 0" class="texte-doux">Aucune randonnée à afficher pour l'instant.</p>
  <p v-else-if="nbRandonnees" class="texte-doux">
    {{ nbRandonnees }} randonnée{{ nbRandonnees > 1 ? 's' : '' }} — cliquez sur une trace pour l'ouvrir.
  </p>
  <div ref="conteneur" class="carte"></div>
</template>

<style scoped>
.carte { height: calc(100vh - 220px); min-height: 400px; border-radius: var(--rayon); border: 1px solid var(--bordure); z-index: 0; }
</style>
