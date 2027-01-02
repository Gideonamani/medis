import { build } from 'vite';

await build({
  mode: 'review',
  publicDir: false,
  base: '/',
  build: { outDir: '../build/review-site', rollupOptions: { input: 'review.html' } },
});
