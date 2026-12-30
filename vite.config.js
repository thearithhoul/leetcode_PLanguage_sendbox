import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  // Ruff loads a .wasm file, which Vite's dependency bundling breaks.
  optimizeDeps: { exclude: ['@astral-sh/ruff-wasm-web'] },
})
