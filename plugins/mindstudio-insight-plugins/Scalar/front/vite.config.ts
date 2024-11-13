import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import legacy from '@vitejs/plugin-legacy';
import { join } from 'path';

// https://vitejs.dev/config/
export default defineConfig({
  base: './',
  plugins: [
    react(),
    legacy({
      targets: ['defaults', 'not IE 11'],
    }),
  ],
  resolve: {
    alias: {
      '@': join(__dirname, './src'),
    },
  },
  build: {
    manifest: true,
  },
  // esbuild: {
  //   drop: ['console', 'debugger']
  // },
});
