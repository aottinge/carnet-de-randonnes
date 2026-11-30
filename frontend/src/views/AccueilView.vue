<script setup>
// Page d'accueil : import de fichiers GPX et liste des randonnées.
import { onMounted, ref } from 'vue'
import { listerRandonnees, supprimerRandonnee } from '../api/randonnees'
import ListeRandonnees from '../components/ListeRandonnees.vue'
import ZoneImport from '../components/ZoneImport.vue'

const randonnees = ref([])
const chargement = ref(true)
const erreur = ref(null)

async function charger() {
  try {
    randonnees.value = await listerRandonnees()
    erreur.value = null
  } catch (e) {
    erreur.value = `Impossible de charger les randonnées : ${e.message}`
  } finally {
    chargement.value = false
  }
}

async function supprimer(rando) {
  if (!confirm(`Supprimer définitivement « ${rando.nom} » ?`)) return
  try {
    await supprimerRandonnee(rando.id)
    await charger()
  } catch (e) {
    erreur.value = `Suppression impossible : ${e.message}`
  }
}

onMounted(charger)
</script>

<template>
  <h1>Mes randonnées</h1>
  <ZoneImport @importee="charger" />
  <section class="panneau liste">
    <p v-if="chargement" class="texte-doux">Chargement…</p>
    <p v-else-if="erreur" class="message-erreur">{{ erreur }}</p>
    <ListeRandonnees v-else :randonnees="randonnees" @supprimer="supprimer" />
  </section>
</template>

<style scoped>
.liste { margin-top: 1.25rem; padding: 0.5rem; }
.liste > p { padding: 0.75rem; margin: 0; }
</style>
