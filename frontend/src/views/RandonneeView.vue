<script setup>
// Page de détail d'une randonnée : statistiques, carte et profil altimétrique synchronisés.
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { obtenirProfil, obtenirRandonnee, renommerRandonnee, supprimerRandonnee } from '../api/randonnees'
import CarteTrace from '../components/CarteTrace.vue'
import ProfilAltimetrique from '../components/ProfilAltimetrique.vue'
import TitreModifiable from '../components/TitreModifiable.vue'
import { formaterAltitude, formaterDate, formaterDistance, formaterDuree } from '../utils/format'

const props = defineProps({
  id: { type: Number, required: true },
})

const router = useRouter()
const rando = ref(null)
const profil = ref([])
const erreur = ref(null)
const pointSurvole = ref(null)

const aDesAltitudes = computed(() => profil.value.some((p) => p.altitude_m != null))

const statistiques = computed(() => {
  const r = rando.value
  return [
    { libelle: 'Distance', valeur: formaterDistance(r.distance_m) },
    { libelle: 'Dénivelé +', valeur: formaterAltitude(r.denivele_positif_m) },
    { libelle: 'Dénivelé −', valeur: formaterAltitude(r.denivele_negatif_m) },
    { libelle: 'Durée', valeur: formaterDuree(r.duree_s) },
    { libelle: 'Altitude max', valeur: formaterAltitude(r.altitude_max_m) },
    { libelle: 'Altitude min', valeur: formaterAltitude(r.altitude_min_m) },
  ]
})

async function renommer(nom) {
  const misAJour = await renommerRandonnee(props.id, nom)
  rando.value = { ...rando.value, nom: misAJour.nom }
}

async function supprimer() {
  if (!confirm(`Supprimer définitivement « ${rando.value.nom} » ?`)) return
  try {
    await supprimerRandonnee(props.id)
    router.push({ name: 'accueil' })
  } catch (e) {
    alert(`Suppression impossible : ${e.message}`)
  }
}

onMounted(async () => {
  try {
    // Les deux requêtes sont lancées en parallèle
    const [detail, points] = await Promise.all([obtenirRandonnee(props.id), obtenirProfil(props.id)])
    rando.value = detail
    profil.value = points
  } catch (e) {
    erreur.value = e.statut === 404 ? "Cette randonnée n'existe pas (ou plus)." : e.message
  }
})
</script>

<template>
  <RouterLink to="/" class="retour">← Mes randonnées</RouterLink>

  <p v-if="erreur" class="message-erreur">{{ erreur }}</p>
  <p v-else-if="!rando" class="texte-doux">Chargement…</p>

  <template v-else>
    <div class="titre">
      <div>
        <TitreModifiable :nom="rando.nom" :enregistrer="renommer" />
        <p class="texte-doux sous-titre">
          {{ formaterDate(rando.date_debut) }} · {{ rando.nom_fichier }} · {{ rando.nb_points }} points
        </p>
      </div>
      <button class="bouton danger" type="button" @click="supprimer">Supprimer</button>
    </div>

    <dl class="statistiques">
      <div v-for="s in statistiques" :key="s.libelle" class="panneau tuile">
        <dt>{{ s.libelle }}</dt>
        <dd>{{ s.valeur }}</dd>
      </div>
    </dl>

    <CarteTrace :trace="rando.trace" :point-survole="pointSurvole" />

    <section class="panneau bloc-profil">
      <h2>Profil altimétrique</h2>
      <template v-if="aDesAltitudes">
        <p class="texte-doux aide">Survolez le graphique pour situer le point sur la carte.</p>
        <ProfilAltimetrique :profil="profil" @survol="pointSurvole = $event" />
      </template>
      <p v-else class="texte-doux">Ce fichier GPX ne contient pas d'altitudes.</p>
    </section>
  </template>
</template>

<style scoped>
.retour { display: inline-block; margin-bottom: 0.75rem; text-decoration: none; }
.titre { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; flex-wrap: wrap; }
.sous-titre { margin: 0 0 1rem; font-size: 0.9rem; }
.statistiques {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 0.75rem;
  margin: 0 0 1rem;
}
.tuile { padding: 0.75rem 1rem; }
.tuile dt { font-size: 0.8rem; color: var(--texte-doux); }
.tuile dd { margin: 0; font-size: 1.35rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.bloc-profil { margin-top: 1rem; }
.bloc-profil h2 { margin-bottom: 0.1rem; }
.aide { margin: 0 0 0.5rem; font-size: 0.85rem; }
</style>
