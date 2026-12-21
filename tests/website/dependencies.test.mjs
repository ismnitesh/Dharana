import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

test('all locked css-what copies include the security fixes in 8.1.0',()=>{
  const {packages}=JSON.parse(readFileSync(new URL('../../website/package-lock.json',import.meta.url),'utf8'));
  for(const [path,{version}] of Object.entries(packages)){
    if(!path.endsWith('node_modules/css-what')) continue;
    const [major,minor]=version.split('.').map(Number);
    assert.ok(major>8 || (major===8 && minor>=1),path+' '+version);
  }
});

test('SVGO optimizes a stylesheet through the patched selector parser',async()=>{
  const {createRequire}=await import('node:module');
  const require=createRequire(new URL('../../website/package.json',import.meta.url));
  const {optimize}=require('svgo');
  const {data}=optimize('<svg xmlns="http://www.w3.org/2000/svg"><style>.marker{fill:red}</style><path class="marker" d="M0 0h5v5z"/></svg>');
  assert.match(data,/(?:fill="|style="fill:)(red|#f00)"/);
  assert.doesNotMatch(data,/class="marker"/);
});
