// Mise en forme des valeurs pour l'affichage (unités françaises).

const nombre = (valeur, decimales = 0) =>
  valeur.toLocaleString('fr-FR', { minimumFractionDigits: decimales, maximumFractionDigits: decimales })

/** 12345.6 → « 12,3 km » */
export const formaterDistance = (metres) => `${nombre(metres / 1000, 1)} km`

/** 412.4 → « 412 m » ; null → « — » */
export const formaterAltitude = (metres) => (metres == null ? '—' : `${nombre(Math.round(metres))} m`)

/** 5400 → « 1 h 30 » ; 2700 → « 45 min » ; null → « — » */
export function formaterDuree(secondes) {
  if (secondes == null) return '—'
  const minutesTotales = Math.round(secondes / 60)
  const heures = Math.floor(minutesTotales / 60)
  const minutes = minutesTotales % 60
  if (heures === 0) return `${minutes} min`
  return `${heures} h ${String(minutes).padStart(2, '0')}`
}

/** Date ISO → « 14 juil. 2026 » ; null → « — » */
export function formaterDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' })
}
