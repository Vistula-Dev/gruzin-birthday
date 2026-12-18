import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({ site: 'https://vistula-dev.github.io', base: '/gruzin-birthday/', output: 'static', vite: { plugins: [tailwindcss()] } });
