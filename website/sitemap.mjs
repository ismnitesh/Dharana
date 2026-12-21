import { readdirSync, writeFileSync } from 'node:fs';

const pages = readdirSync('dist', {recursive:true})
  .filter(file => file.endsWith('.html') && file !== '404.html')
  .map(file => file === 'index.html' ? '' : file)
  .sort();

const urls = pages.map(path => '<url><loc>https://dharana.niteshagrawal.net/' + path + '</loc></url>');
writeFileSync('dist/sitemap.xml', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
  urls.join('\n') + '\n</urlset>\n');
