// Routes de l'application
import { createRouter, createWebHistory } from 'vue-router'
import AccueilView from './views/AccueilView.vue'

export default createRouter({
  history: createWebHistory(),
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
