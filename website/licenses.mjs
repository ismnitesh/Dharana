import {copyFileSync, readFileSync, writeFileSync} from 'node:fs';

copyFileSync('../LICENSE', 'dist/LICENSE.txt');
const notices = [
  ['Astro', 'astro/LICENSE'],
  ['Pagefind', 'pagefind/LICENSE/LICENSE'],
  ['vscode-ripgrep', 'pagefind/LICENSE/LICENSE-vscode-ripgrep'],
].map(([name, path]) => name + '\n\n' + readFileSync('node_modules/' + path, 'utf8'));
writeFileSync('dist/THIRD-PARTY.txt', notices.join('\n\n'));
