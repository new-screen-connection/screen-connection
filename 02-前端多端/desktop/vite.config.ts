import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath, URL } from 'node:url';

// 多页面入口：index.html（主窗口，Vue 应用）+ panel.html / notify.html（legacy 自包含页面，保持 Tauri 窗口路径不变）
// 通用代码（类型、命令封装、组件、样式令牌）位于 ../shared，桌面端与手机端共用。
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@shared': fileURLToPath(new URL('../shared/src', import.meta.url)),
    },
  },
  server: {
    // 显式绑 IPv4：部分 Windows 环境（含本机）默认只听 [::1]，
    // WebView2 解析 localhost 走 127.0.0.1 会连不上，表现为白屏
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    fs: {
      allow: ['..'],
    },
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
