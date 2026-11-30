<script setup>
// Profil altimétrique (Chart.js). Émet « survol » avec le point survolé, ou null en sortie.
import {
  Chart, Filler, LinearScale, LineController, LineElement, PointElement, Tooltip,
} from 'chart.js'
import { onBeforeUnmount, onMounted, ref } from 'vue'

// Enregistrement des seuls modules utilisés (Chart.js est « tree-shakable »)
Chart.register(LineController, LineElement, PointElement, LinearScale, Filler, Tooltip)

const props = defineProps({
  // Liste de { distance_m, altitude_m, lat, lon }
  profil: { type: Array, required: true },
})
const emit = defineEmits(['survol'])

const canevas = ref(null)
let graphique = null
let dernierIndex = null

const km = (metres) => (metres / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })

// Petit plugin maison : trait vertical sous le curseur, pour lire le profil plus facilement
const ligneVerticale = {
  id: 'ligneVerticale',
  afterDatasetsDraw(chart) {
    const actif = chart.tooltip?.getActiveElements()?.[0]
    if (!actif) return
    const { ctx, chartArea } = chart
    ctx.save()
    ctx.strokeStyle = 'rgba(43, 108, 176, 0.6)'
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(actif.element.x, chartArea.top)
    ctx.lineTo(actif.element.x, chartArea.bottom)
    ctx.stroke()
    ctx.restore()
  },
}

function signalerSurvol(index) {
  if (index === dernierIndex) return // évite d'émettre à chaque pixel sur le même point
  dernierIndex = index
  emit('survol', index == null ? null : props.profil[index])
}

onMounted(() => {
  const ctx = canevas.value.getContext('2d')
  const degrade = ctx.createLinearGradient(0, 0, 0, 260)
  degrade.addColorStop(0, 'rgba(47, 107, 79, 0.45)')
  degrade.addColorStop(1, 'rgba(47, 107, 79, 0.03)')

  graphique = new Chart(ctx, {
    type: 'line',
    data: {
      datasets: [{
        data: props.profil.map((p) => ({ x: p.distance_m / 1000, y: p.altitude_m })),
        borderColor: '#2f6b4f',
        borderWidth: 2,
        backgroundColor: degrade,
        fill: 'start',
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: '#2b6cb0',
        tension: 0.2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      // Survol par abscisse : pas besoin de viser exactement la courbe
      interaction: { mode: 'index', intersect: false },
      scales: {
        x: { type: 'linear', min: 0, max: props.profil.at(-1).distance_m / 1000,
             title: { display: true, text: 'Distance (km)' }, ticks: { callback: (v) => km(v * 1000) } },
        y: { title: { display: true, text: 'Altitude (m)' }, grace: '10%' },
      },
      plugins: {
        tooltip: {
          displayColors: false,
          callbacks: {
            title: (elements) => `${km(elements[0].parsed.x * 1000)} km`,
            label: (element) => `${Math.round(element.parsed.y)} m`,
          },
        },
      },
      onHover: (_evenement, elements) => signalerSurvol(elements.length ? elements[0].index : null),
    },
    plugins: [ligneVerticale],
  })
})

onBeforeUnmount(() => graphique?.destroy())
</script>

<template>
  <div class="profil" @mouseleave="signalerSurvol(null)">
    <canvas ref="canevas" aria-label="Profil altimétrique de la randonnée" role="img"></canvas>
  </div>
</template>

<style scoped>
.profil { position: relative; height: 260px; }
</style>
