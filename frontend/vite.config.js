import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// По умолчанию ассеты собираются с префиксом /static/ и пишутся прямо в
// backend/static, чтобы Django (whitenoise) раздавал фронтенд без nginx.
// В docker-сборке переменные переопределяются: VITE_BASE=/ VITE_OUT_DIR=dist
const base = process.env.VITE_BASE || '/static/'
const outDir = process.env.VITE_OUT_DIR || '../backend/static'

// в dev-режиме запросы /api и /admin проксируются на Django (localhost:8000)
export default defineConfig({
  plugins: [vue()],
  base,
  build: {
    outDir,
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
