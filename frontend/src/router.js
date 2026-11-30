// Routes de l'application
import { createRouter, createWebHashHistory } from 'vue-router'
import AccueilView from './views/AccueilView.vue'

export default createRouter({
  // Mode « hash » (URL en /#/...) : GitHub Pages ne sait pas rediriger les routes
  // vers index.html, un rechargement sur /randonnees/3 donnerait sinon une 404.
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'accueil', component: AccueilView },
    // Les autres pages sont chargées à la demande (Leaflet et Chart.js n'alourdissent pas l'accueil)
    {
      path: '/randonnees/:id',
      name: 'randonnee',
      component: () => import('./views/RandonneeView.vue'),
      props: (route) => ({ id: Number(route.params.id) }),
    },
    { path: '/carte', name: 'carte', component: () => import('./views/CarteGlobaleView.vue') },
    { path: '/:cheminInconnu(.*)', redirect: '/' },
  ],
})
