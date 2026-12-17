import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

// 多页面入口：index.html（主窗口，Vue 应用）+ panel.html / notify.html（legacy 自包含页面，保持 Tauri 窗口路径不变）
export default defineConfig({
  plugins: [vue()],
  clearScreen: false,
  server: {
    // 显式绑 IPv4：部分 Windows 环境（含本机）默认只听 [::1]，
    // WebView2 解析 localhost 走 127.0.0.1 会连不上，表现为白屏
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
  },
  build: {
    target: 'chrome110',
    minify: 'esbuild',
    rollupOptions: {
      input: {
        index: 'index.html',
        panel: 'panel.html',
        notify: 'notify.html',
      },
    },
  },
});
