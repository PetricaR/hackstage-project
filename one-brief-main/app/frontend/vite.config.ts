import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import path from 'node:path'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': path.resolve(__dirname, './src') },
  },
  server: {
    // Dev: the SPA runs on :5173 and proxies the API through to uvicorn on :8000.
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
  build: {
    // Build straight into the backend's static dir, which FastAPI mounts at "/".
    outDir: '../backend/static',
    emptyOutDir: true,
  },
})
