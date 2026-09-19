import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// 浏览器只访问开发服务，接口与上传资源由代理转发到本机后端，后端无需暴露到局域网
const backendProxy = {
  '/api': {
    target: 'http://127.0.0.1:4740',
    changeOrigin: true
  }
}

export default defineConfig({
  base: './',
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    host: '0.0.0.0',
    port: 4739,
    proxy: backendProxy
  },
  preview: {
    host: '0.0.0.0',
    proxy: backendProxy
  }
})
