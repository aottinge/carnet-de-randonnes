<script setup>
// Titre de randonnée modifiable sur place (bouton « Renommer », Entrée pour valider, Échap pour annuler).
import { nextTick, ref } from 'vue'

const props = defineProps({
  nom: { type: String, required: true },
  // Fonction asynchrone qui enregistre le nouveau nom (lève une erreur en cas d'échec)
  enregistrer: { type: Function, required: true },
})

const edition = ref(false)
const saisie = ref('')
const erreur = ref(null)
const enCours = ref(false)
const champ = ref(null)

async function commencer() {
  saisie.value = props.nom
  erreur.value = null
  edition.value = true
  await nextTick()
  champ.value.select()
}

async function valider() {
  const nom = saisie.value.trim()
  if (!nom) {
    erreur.value = 'Le nom ne peut pas être vide.'
    return
  }
  if (nom === props.nom) {
    edition.value = false
    return
  }
  enCours.value = true
  try {
    await props.enregistrer(nom)
    edition.value = false
  } catch (e) {
    erreur.value = e.message
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <form v-if="edition" class="edition" @submit.prevent="valider">
    <input
      ref="champ"
      v-model="saisie"
      maxlength="200"
      aria-label="Nouveau nom de la randonnée"
      :disabled="enCours"
      @keydown.esc="edition = false"
    />
    <button class="bouton principal" type="submit" :disabled="enCours">Enregistrer</button>
    <button class="bouton" type="button" @click="edition = false">Annuler</button>
    <p v-if="erreur" class="message-erreur">{{ erreur }}</p>
  </form>
  <div v-else class="affichage">
    <h1>{{ nom }}</h1>
    <button class="bouton" type="button" @click="commencer">Renommer</button>
  </div>
</template>

<style scoped>
.affichage, .edition { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.1rem; }
.affichage h1 { margin: 0; }
input {
  font: inherit;
  font-size: 1.3rem;
  font-weight: 700;
  padding: 0.2rem 0.5rem;
  border: 1px solid var(--sapin-clair);
  border-radius: 6px;
  min-width: min(28rem, 100%);
}
.edition p { width: 100%; margin: 0; }
</style>
