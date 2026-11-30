<script setup>
// Tableau des randonnées avec leurs statistiques.
import { RouterLink } from 'vue-router'
import { formaterAltitude, formaterDate, formaterDistance, formaterDuree } from '../utils/format'

defineProps({
  randonnees: { type: Array, required: true },
})
// La suppression est confiée au parent, qui recharge ensuite la liste
const emit = defineEmits(['supprimer'])
</script>

<template>
  <p v-if="!randonnees.length" class="texte-doux vide">
    Aucune randonnée pour l'instant. Importez un fichier GPX (par exemple ceux du dossier
    <code>donnees-demo/</code>).
  </p>
  <div v-else class="defilement">
    <table>
      <thead>
        <tr>
          <th>Nom</th>
          <th>Date</th>
          <th class="nombre">Distance</th>
          <th class="nombre">D+</th>
          <th class="nombre">D−</th>
          <th class="nombre">Durée</th>
          <th class="nombre">Alt. max</th>
          <th><span class="visuellement-cache">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="rando in randonnees" :key="rando.id">
          <td><RouterLink :to="{ name: 'randonnee', params: { id: rando.id } }">{{ rando.nom }}</RouterLink></td>
          <td>{{ formaterDate(rando.date_debut) }}</td>
          <td class="nombre">{{ formaterDistance(rando.distance_m) }}</td>
          <td class="nombre">{{ formaterAltitude(rando.denivele_positif_m) }}</td>
          <td class="nombre">{{ formaterAltitude(rando.denivele_negatif_m) }}</td>
          <td class="nombre">{{ formaterDuree(rando.duree_s) }}</td>
          <td class="nombre">{{ formaterAltitude(rando.altitude_max_m) }}</td>
          <td class="actions">
            <button
              class="bouton danger"
              type="button"
              :aria-label="`Supprimer ${rando.nom}`"
              title="Supprimer"
              @click="emit('supprimer', rando)"
            >✕</button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.defilement { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 0.6rem 0.75rem; text-align: left; border-bottom: 1px solid var(--bordure); white-space: nowrap; }
th { font-size: 0.85rem; color: var(--texte-doux); font-weight: 600; }
tbody tr:hover { background: #f3f7f4; }
.nombre { text-align: right; font-variant-numeric: tabular-nums; }
td a { font-weight: 600; text-decoration: none; }
td a:hover { text-decoration: underline; }
.vide { margin: 0; }
.actions { width: 1%; padding-left: 0; }
.actions .bouton { padding: 0.1rem 0.5rem; opacity: 0.5; }
tr:hover .actions .bouton, .actions .bouton:focus-visible { opacity: 1; }
.visuellement-cache { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
</style>
