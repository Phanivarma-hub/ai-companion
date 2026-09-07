import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './'),
    },
  },
  define: {
    'process.env.NODE_ENV': JSON.stringify('production'),
  },
  build: {
    outDir: 'renderer/dist',
    emptyOutDir: true,
    lib: {
      entry: path.resolve(__dirname, 'renderer/orb-entry.tsx'),
      name: 'OrbBundle',
      fileName: () => 'orb-bundle.js',
      formats: ['iife'],
    },
  },
});
