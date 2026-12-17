import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath, URL } from 'node:url';

// 手机端（移动优先 H5 / PWA）：类型、命令封装、组件与样式令牌复用 ../shared。
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@shared': fileURLToPath(new URL('../shared/src', import.meta.url)),
    },
  },
  server: {
    // 监听局域网，手机与电脑同一 Wi-Fi 时可直接用手机访问电脑 IP:5174 真机调试
    host: '0.0.0.0',
    port: 5174,
    strictPort: true,
    fs: {
      allow: ['..'],
    },
  },
  preview: {
    host: '0.0.0.0',
    port: 4174,
  },
  build: {
    target: 'es2020',
    outDir: 'dist',
  },
});
