import { defineConfig } from 'vite';

/**
 * Vite configuration for MEDIS Interactive 3D Model Preview Lab.
 * Uses relative/configurable base so deployments work cleanly under GitHub Pages
 * repository subpaths (e.g., https://gideonamani.github.io/medis/) as well as local dev.
 */
export default defineConfig({
  base: process.env.PREVIEW_LAB_BASE ?? './',
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    target: 'es2022',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          three: ['three'],
        },
      },
    },
  },
  server: {
    port: 5173,
    strictPort: false,
  },
});
