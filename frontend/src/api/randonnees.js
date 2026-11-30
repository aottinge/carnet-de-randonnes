// Client HTTP de l'API : tous les appels réseau du front passent par ce module.

// En local, VITE_API_URL est vide : les appels passent par le proxy Vite.
// En production (GitHub Pages), elle contient l'adresse de l'API hébergée sur Render.
const BASE = `${import.meta.env.VITE_API_URL ?? ''}/api/randonnees`

/** Erreur renvoyée par l'API, avec son code HTTP et le message « detail » de FastAPI. */
export class ErreurApi extends Error {
  constructor(statut, message) {
    super(message)
    this.statut = statut
  }
}

async function requete(url, options = {}) {
  const reponse = await fetch(url, options)
  if (!reponse.ok) {
    let message = `Erreur ${reponse.status}`
    try {
      const corps = await reponse.json()
      // FastAPI renvoie soit une chaîne, soit une liste d'erreurs de validation
      message = typeof corps.detail === 'string' ? corps.detail : corps.detail?.[0]?.msg ?? message
    } catch {
      // corps non JSON : on garde le message générique
    }
    throw new ErreurApi(reponse.status, message)
  }
  return reponse.status === 204 ? null : reponse.json()
}

export const listerRandonnees = () => requete(BASE)

export const obtenirRandonnee = (id) => requete(`${BASE}/${id}`)

export const obtenirProfil = (id) => requete(`${BASE}/${id}/profil`)

export const obtenirCarteGlobale = () => requete(`${BASE}/geojson`)

export function importerGpx(fichier) {
  const formulaire = new FormData()
  formulaire.append('fichier', fichier)
  return requete(BASE, { method: 'POST', body: formulaire })
}

export const renommerRandonnee = (id, nom) =>
  requete(`${BASE}/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nom }),
  })

export const supprimerRandonnee = (id) => requete(`${BASE}/${id}`, { method: 'DELETE' })
