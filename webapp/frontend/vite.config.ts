import {defineConfig} from 'vite';
import tailwindcss from '@tailwindcss/vite';
import {fileURLToPath} from 'node:url';

export default defineConfig({
  plugins: [tailwindcss()],
  resolve: {alias: {'@': fileURLToPath(new URL('./src', import.meta.url))}},
  esbuild: {jsx: 'automatic'},
  server: {host: '127.0.0.1', port: 5176, strictPort: true, proxy: {'/api': 'http://127.0.0.1:8766'}},
});
