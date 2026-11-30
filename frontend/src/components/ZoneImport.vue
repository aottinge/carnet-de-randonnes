<script setup>
// Zone d'import : glisser-déposer un ou plusieurs fichiers .gpx (ou les choisir au clic).
import { ref } from 'vue'
import { importerGpx } from '../api/randonnees'

const emit = defineEmits(['importee'])

const survolee = ref(false)
const enCours = ref(false)
// Résultat de chaque fichier importé : { fichier, ok, message }
const resultats = ref([])
const champFichier = ref(null)

async function importer(fichiers) {
  const gpx = [...fichiers]
  if (!gpx.length) return
  enCours.value = true
  resultats.value = []
  // Import séquentiel : plus simple à suivre et évite de surcharger le serveur
  for (const fichier of gpx) {
    if (!fichier.name.toLowerCase().endsWith('.gpx')) {
      resultats.value.push({ fichier: fichier.name, ok: false, message: "ce n'est pas un fichier .gpx" })
      continue
    }
    try {
      const rando = await importerGpx(fichier)
      resultats.value.push({ fichier: fichier.name, ok: true, message: `« ${rando.nom} » importée` })
      emit('importee', rando)
    } catch (erreur) {
      resultats.value.push({ fichier: fichier.name, ok: false, message: erreur.message })
    }
  }
  enCours.value = false
}

function deposer(evenement) {
  survolee.value = false
  importer(evenement.dataTransfer.files)
}

function choisir(evenement) {
  importer(evenement.target.files)
  evenement.target.value = '' // permet de re-sélectionner le même fichier
}
</script>

<template>
  <div
    class="zone"
    :class="{ survolee, 'en-cours': enCours }"
    role="button"
    tabindex="0"
    @click="champFichier.click()"
    @keydown.enter.space.prevent="champFichier.click()"
    @dragenter.prevent="survolee = true"
    @dragover.prevent="survolee = true"
    @dragleave.prevent="survolee = false"
    @drop.prevent="deposer"
  >
    <input ref="champFichier" type="file" accept=".gpx" multiple hidden @change="choisir" />
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 16V4m0 0-4 4m4-4 4 4M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
    </svg>
    <p v-if="enCours"><strong>Import en cours…</strong></p>
    <p v-else><strong>Glissez vos fichiers .gpx ici</strong> ou cliquez pour les choisir</p>
  </div>
  <ul v-if="resultats.length" class="resultats">
    <li v-for="r in resultats" :key="r.fichier" :class="r.ok ? 'ok' : 'message-erreur'">
      {{ r.ok ? '✓' : '✗' }} {{ r.fichier }} : {{ r.message }}
    </li>
  </ul>
</template>

<style scoped>
.zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  padding: 1.5rem;
  border: 2px dashed var(--bordure);
  border-radius: var(--rayon);
  background: var(--carte);
  color: var(--texte-doux);
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
.zone:hover, .zone:focus-visible { border-color: var(--sapin-clair); outline: none; }
.zone.survolee { border-color: var(--sapin-clair); background: #eaf3ed; }
.zone.en-cours { opacity: 0.7; pointer-events: none; }
.zone p { margin: 0; }
.zone strong { color: var(--texte); }
svg { width: 32px; height: 32px; fill: none; stroke: var(--sapin-clair); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.resultats { list-style: none; padding: 0; margin: 0.75rem 0 0; font-size: 0.95rem; }
.ok { color: var(--sapin-clair); }
</style>
