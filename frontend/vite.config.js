import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// в dev-режиме запросы /api и /admin проксируются на Django (localhost:8000)
export default defineConfig({
  plugins: [vue()],
  // ассеты собираются с префиксом /static/ и пишутся прямо в backend/static,
  // чтобы Django (whitenoise) мог раздавать фронтенд без nginx
  base: '/static/',
  build: {
    outDir: '../backend/static',
    emptyOutDir: true,
  },
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/admin': 'http://localhost:8000',
      '/media': 'http://localhost:8000',
    },
  },
})
