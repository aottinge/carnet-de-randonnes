import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Configuration Vite.
// Le proxy redirige /api vers le backend : le front et l'API partagent la même origine,
// ce qui évite toute configuration CORS.
export default defineConfig({
  plugins: [vue()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': process.env.API_URL || 'http://localhost:8000',
    },
    // Surveillance par scrutation : nécessaire pour le rechargement à chaud via un volume Docker sur macOS
    watch: { usePolling: true },
  },
})
