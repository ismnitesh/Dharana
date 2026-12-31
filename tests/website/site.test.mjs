import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync,readdirSync} from 'node:fs';
import {snapshot,simulate,tools} from '../../website/src/model.ts';

test('effective and recorded dates bound available decisions independently',()=>{
  assert.equal(snapshot(1,5).database,'MongoDB');
  assert.equal(snapshot(2,1).database,'MongoDB');
  assert.equal(snapshot(2,2).database,'PostgreSQL');
  assert.equal(snapshot(5,5).events.length,6);
  assert.equal(snapshot(0,5).events.length,1);
  assert.match(snapshot(3,3).events.at(-1).title,/Redis/);
});
test('sample requests work and invalid inputs have recovery instructions',()=>{
  for(const tool of tools) assert.ok(!simulate(tool,tool.args).error_code,tool.name);
  for(const args of [{}, {...tools[0].args,owner_id:'other'}, {...tools[0].args,project:'Bad slug'}])
    assert.ok(simulate(tools[0],args).recovery_hint);
});
const root=new URL('../../website/dist/',import.meta.url);
test('pages and local assets resolve on a static origin',()=>{
  const files=readdirSync(root,{recursive:true}).filter(f=>f.endsWith('.html'));
  assert.ok(files.length>=22);
  for(const file of files){
    const html=readFileSync(new URL(file,root),'utf8');
    for(const [,path] of html.matchAll(/(?:href|src)="(\/[^"]*)"/g)){
      const url=new URL(path==='/'?'/index.html':path,'https://example.org');
      const target=new URL(url.pathname.slice(1),root);
      assert.ok(existsSync(target),file+' '+path);
      if(url.hash) assert.ok(readFileSync(target,'utf8').includes('id="'+url.hash.slice(1)+'"'),path);
    }
  }
  assert.ok(existsSync(new URL('pagefind/pagefind.js',root)));
});
test('recording guide covers all required inputs',()=>{
  const guide=readFileSync(new URL('docs/record_memory.html',root),'utf8');
  for(const key of ['project','title','content','memory_type']) assert.match(guide,new RegExp('<code>'+key+'</code>'));
});

test('the full sitemap and accessible menu are available on every page',()=>{
  const sitemap=readFileSync(new URL('sitemap.xml',root),'utf8');
  for(const file of readdirSync(root,{recursive:true}).filter(path=>path.endsWith('.html')&&path!=='404.html')){
    const page=readFileSync(new URL(file,root),'utf8');
    assert.ok(page.includes('aria-controls="navigation"'),file);
    assert.ok(sitemap.includes('/'+(file==='index.html'?'':file)+'</loc>'),file);
  }
});
test('timeline validation catches reversed bounds and out-of-range limits',()=>{
  const timeline=tools.find(tool=>tool.name==='get_project_timeline');
  for(const change of [{limit:31},{since:'2026-04-01T00:00:00Z'},{limit:1.2},{memory_types:['test']}]){
    assert.equal(simulate(timeline,{...timeline.args,...change}).error_code,'INVALID_ARGUMENT');
  }
});

test('calendar validation rejects normalized dates and incomplete times',()=>{
  const timeline=tools.find(tool=>tool.name==='get_project_timeline');
  for(const since of ['2026-02-30T00:00:00Z','2026-02-21T00:00Z','2026-02-21T24:00:00Z']){
    assert.equal(simulate(timeline,{...timeline.args,since}).error_code,'INVALID_ARGUMENT');
  }
  assert.ok(!simulate(timeline,{...timeline.args,since:'2024-02-29T16:00:00.456+05:30'}).error_code);
});
test('search has no implicit dialog close on Enter',()=>{
  const page=readFileSync(new URL('docs/start.html',root),'utf8');
  assert.doesNotMatch(page,/<form method="dialog"[^>]*>\s*<input[^>]*type="search"/);
});

test('all five guides match the local gateway and the roadmap distinguishes rollout',()=>{
  assert.equal(tools.length,5);
  for(const tool of tools){
    const page=readFileSync(new URL('docs/'+tool.name+'.html',root),'utf8');
    assert.ok(page.includes('Implemented · dharana:'+tool.scope),tool.name);
    assert.doesNotMatch(page,/Proposed contract|Until this ships/);
  }
  const roadmap=readFileSync(new URL('roadmap.html',root),'utf8');
  assert.match(roadmap,/3\.1\.1/);
  assert.match(roadmap,/Verified locally/);
});

test('retrieval examples enforce distinct search limits and valid corrections',()=>{
  const search=tools.find(t=>t.name==='search_memory');
  const retire=tools.find(t=>t.name==='invalidate_fact');
  assert.match(search.response.results[0].fact_id,/^checkout-api\/[0-9a-f-]{36}$/);
  for (const [tool,change] of [[search,{query:' '}],[search,{limit:16}],[retire,{reason:' '}],[retire,{fact_id:'demo-1'}],[retire,{invalid_at:'2999-01-01T00:00:00Z'}]]){
    assert.equal(simulate(tool,{...tool.args,...change}).error_code,'INVALID_ARGUMENT');
  }
  assert.ok(!simulate(search,{...search.args,limit:15}).error_code);
});

test('static site ships the project license and upstream notices',()=>{
  const read=path=>readFileSync(new URL(path,root),'utf8');
  const license=read('../../LICENSE');
  assert.match(license,/Apache License\s+Version 2\.0, January 2004/);
  assert.equal(read('LICENSE.txt'),license);
  const notices=read('THIRD-PARTY.txt');
  for(const file of ['astro/LICENSE','pagefind/LICENSE/LICENSE','pagefind/LICENSE/LICENSE-vscode-ripgrep']){
    assert.ok(notices.includes(read('../node_modules/'+file)),file);
  }
  for(const path of ['LICENSE.txt','THIRD-PARTY.txt']){
    assert.ok(read('index.html').includes('href="/'+path+'"'),path);
  }
});

function codeLines(html){
  const lines=[];
  for(const [,block] of html.matchAll(/<pre\b[^>]*><code[^>]*>([\s\S]*?)<\/code><\/pre>/g)){
    for(const line of block.split('\n')){
      lines.push(Array.from(line.matchAll(/<span[^>]*>([^<]+)<\/span>/g),m=>m[1]).join(''));
    }
  }
  return lines;
}

test('trial commands must be complete code lines',()=>{
  const html='<p>sh scripts/local.sh check</p><pre><code><span>sh scripts/local.sh check-extra</span></code></pre>';
  assert.deepEqual(codeLines(html),['sh scripts/local.sh check-extra']);
});

test('the offline trial is discoverable and distinguishes local and remote clients',()=>{
  const start=codeLines(readFileSync(new URL('docs/start.html',root),'utf8'));
  assert.ok(start.includes('sh scripts/local.sh check'));
  assert.ok(start.includes('sh scripts/local.sh down'));
  const guide=readFileSync(new URL('docs/integrations.html',root),'utf8');
  assert.match(guide,/Codex and agy.*verified locally/i);
  assert.match(guide,/Gemini.*unverified/i);
  const roadmap=readFileSync(new URL('roadmap.html',root),'utf8');
  assert.match(roadmap,/3\.1\.2/);
  assert.match(roadmap,/FalkorDB/);
});

test('the portfolio link appears once per page in the footer credit',()=>{
  const link='href="https://niteshagrawal.net"';
  for(const file of readdirSync(root,{recursive:true}).filter(f=>f.endsWith('.html'))){
    const html=readFileSync(new URL(file,root),'utf8');
    assert.equal(html.split(link).length-1,1,file);
    const footer=html.split('<footer')[1]?.split('</footer>')[0];
    assert.ok(footer?.includes('Built by <a '+link+'>Nitesh Agrawal'),file);
  }
});

test('visitors can find the repository and start from an empty directory',()=>{
  const repo='https://github.com/ismnitesh/Dharana';
  for(const file of readdirSync(root,{recursive:true}).filter(f=>f.endsWith('.html'))){
    const html=readFileSync(new URL(file,root),'utf8');
    for(const tag of ['nav','footer']){
      const section=html.split('<'+tag)[1]?.split('</'+tag+'>')[0];
      assert.ok(section?.includes('href="'+repo+'"'),file+' '+tag);
    }
  }
  const home=readFileSync(new URL('index.html',root),'utf8');
  const intro=home.split('class="intro"')[1].split('class="art"')[0];
  for(const url of [repo,'/docs/start.html#offline-trial','/playground.html']){
    assert.ok(intro.includes('href="'+url+'"'),url);
  }
  const guide=readFileSync(new URL('docs/start.html',root),'utf8');
  assert.deepEqual(codeLines(guide).slice(0,6),[
    'git clone '+repo+'.git','cd Dharana','uv sync --locked',
    'sh scripts/local.sh up','sh scripts/local.sh check','sh scripts/local.sh down',
  ]);
  assert.ok(guide.includes('href="/docs/integrations.html"'));
});

test('pages publish Open Graph and Twitter preview metadata with a 1200x630 PNG card',()=>{
  const png=readFileSync(new URL('og.png',root));
  assert.deepEqual([...png.subarray(0,8)],[0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a]);
  assert.equal(png.readUInt32BE(16),1200);
  assert.equal(png.readUInt32BE(20),630);
  const image='https://dharana.niteshagrawal.net/og.png';
  for(const file of readdirSync(root,{recursive:true}).filter(f=>f.endsWith('.html'))){
    const html=readFileSync(new URL(file,root),'utf8');
    for(const tag of [
      'property="og:title"',
      'property="og:description"',
      'property="og:type" content="website"',
      'property="og:url" content="https://dharana.niteshagrawal.net/',
      'property="og:image" content="'+image+'"',
      'property="og:image:width" content="1200"',
      'property="og:image:height" content="630"',
      'name="twitter:card" content="summary_large_image"',
      'name="twitter:image" content="'+image+'"',
    ]){
      assert.ok(html.includes(tag),file+' missing '+tag);
    }
  }
});
