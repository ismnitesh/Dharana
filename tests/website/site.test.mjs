import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { historyAt } from '../../website/timeline.mjs';

test('only decisions made by the selected date affect recall', () => {
  assert.deepEqual([0, 1, 2].map(i => historyAt(i).database),
    ['MongoDB', 'PostgreSQL', 'PostgreSQL']);
  assert.equal(historyAt(0).events.length, 1);
  assert.match(historyAt(2).events.at(-1), /Redis/);
});

test('page links resolve inside the static directory', () => {
  const root = new URL('../../website/', import.meta.url);
  const html = readFileSync(new URL('index.html', root), 'utf8');
  for (const [, path] of html.matchAll(/(?:href|src)="([^"]+)"/g)) {
    if (path.startsWith('#')) assert.ok(html.includes(`id="${path.slice(1)}"`), path);
    else assert.ok(existsSync(new URL(path, root)), path);
  }
});

test('the recording guide names every required field', () => {
  const page = readFileSync(new URL('../../website/index.html', import.meta.url), 'utf8');
  const guide = page.split('<code>record_memory</code>')[1].split('</details>')[0];
  for (const field of ['project', 'title', 'content', 'memory_type']) {
    assert.ok(guide.includes(`<code>${field}</code>`), field);
  }
});
