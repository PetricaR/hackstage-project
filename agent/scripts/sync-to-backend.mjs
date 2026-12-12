import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const distDir = path.resolve(__dirname, '../dist');
const repoRoot =
  process.env.IMOBILIARE_REPO || '/Users/radanpetrica/PFA/Clients/personals/agent-ai-imobiliar';
const targetStaticDir = path.resolve(
  repoRoot,
  'apps/agents/src/imobiliare_agents/web_ui/static'
);

if (!fs.existsSync(distDir)) {
  console.error('dist directory not found. Run vite build first.');
  process.exit(1);
}

fs.rmSync(targetStaticDir, { recursive: true, force: true });
fs.mkdirSync(targetStaticDir, { recursive: true });
fs.cpSync(distDir, targetStaticDir, { recursive: true });
console.log(`Synced React build from ${distDir} -> ${targetStaticDir}`);
