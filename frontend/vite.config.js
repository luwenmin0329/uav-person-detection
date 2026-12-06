import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 开发期把后端相关路径代理到本地 FastAPI（127.0.0.1:8000）
const BACKEND = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [vue()],
  base: './',
  server: {
    port: 28100,
    host: '127.0.0.1',
    proxy: {
      '/api': { target: BACKEND, changeOrigin: true },
      '/uploads': { target: BACKEND, changeOrigin: true },
      '/ws': { target: BACKEND, ws: true, changeOrigin: true },
    },
  },
  build: {
    outDir: 'dist',
    chunkSizeWarningLimit: 1200,
  },
})
