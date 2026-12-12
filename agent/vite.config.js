import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const port = Number(env.AGENT_UI_PORT) || 3010;
  const apiTarget = env.AGENT_API_PROXY_TARGET || 'http://localhost:8090';

  return {
    plugins: [react()],
    server: {
      port,
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
        },
        '/graph': {
          target: apiTarget,
          changeOrigin: true,
        },
        '/oauth': {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
    build: {
      outDir: 'dist',
      emptyOutDir: true,
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.js'],
      restoreMocks: true,
      unstubEnvs: true,
      unstubGlobals: true,
      css: false,
    },
  };
});
