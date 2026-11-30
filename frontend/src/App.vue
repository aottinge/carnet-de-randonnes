<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header class="entete">
    <RouterLink to="/" class="marque">
      <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M2 28 L12 10 L18 20 L22 14 L30 28 Z" /></svg>
      Carnet de randonnées <span>des Vosges</span>
    </RouterLink>
    <nav>
      <RouterLink to="/" exact-active-class="actif">Mes randonnées</RouterLink>
      <RouterLink to="/carte" active-class="actif">Carte globale</RouterLink>
    </nav>
  </header>
  <main class="contenu">
    <RouterView />
  </main>
</template>

<style scoped>
.entete {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 0.75rem 1.5rem;
  background: var(--sapin);
  color: #fff;
}
.marque {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  color: #fff;
  font-weight: 700;
  font-size: 1.15rem;
  text-decoration: none;
}
.marque span { font-weight: 400; opacity: 0.8; }
.marque svg { width: 28px; height: 28px; fill: #cfe3d6; }
nav { display: flex; gap: 0.25rem; }
nav a {
  color: #e4efe8;
  text-decoration: none;
  padding: 0.4rem 0.8rem;
  border-radius: 6px;
}
nav a:hover { background: rgb(255 255 255 / 0.1); }
nav a.actif { background: rgb(255 255 255 / 0.18); color: #fff; }
.contenu { max-width: 1100px; margin: 0 auto; padding: 1.5rem; }
</style>
