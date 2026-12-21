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
