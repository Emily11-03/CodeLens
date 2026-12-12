import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Vite 配置：开发代理转发 /api 到后端
export default defineConfig({
  plugins: [vue()],
  build: {
    // P2-7：pdfjs 为按需懒加载的独立 chunk（实测约 500kB），阈值按其真实体积设 520kB；
    // 其余 chunk 均 < 350kB，禁止用抬高阈值掩盖体积增长。
    chunkSizeWarningLimit: 520,
    // 分包优化（P2-10）：将重型依赖拆分为独立 chunk，降低首屏主包体积
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules')) {
            if (id.includes('pdfjs-dist')) return 'pdfjs'
            if (id.includes('html-to-image')) return 'html-to-image'
            if (id.includes('mammoth')) return 'mammoth'
            if (id.includes('jszip')) return 'jszip'
            return 'vendor'
          }
        },
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/health': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})