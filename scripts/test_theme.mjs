import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const html = readFileSync(new URL('../frontend/index.html', import.meta.url), 'utf8');
const bootstrap = html.match(/<script>([\s\S]*?)<\/script>/)[1];
function load(saved, darkSystem, blocked = false) {
  const root = { dataset: {}, style: {} };
  runInNewContext(bootstrap, {
    document: { documentElement: root },
    localStorage: { getItem: key => { assert.equal(key, 'tracker:theme'); if (blocked) throw Error('Blocked'); return saved; } },
    matchMedia: query => { assert.equal(query, '(prefers-color-scheme: dark)'); return { matches: darkSystem }; },
  });
  return root;
}

test('an explicit choice overrides either system appearance before first paint', () => {
  for (const system of [true, false]) for (const saved of ['dark', 'light']) {
    const root = load(saved, system);
    assert.equal(root.dataset.theme, saved);
    assert.equal(root.style.colorScheme, saved);
  }
});
test('system, missing and invalid preferences follow the device appearance', () => {
  for (const saved of ['system', null, 'invalid']) for (const dark of [true, false]) {
    assert.equal(load(saved, dark).dataset.theme, dark ? 'dark' : 'light');
  }
});
test('blocked browser storage does not prevent appearance initialization', () => {
  assert.equal(load(null, true, true).dataset.theme, 'dark');
  assert.equal(load(null, false, true).dataset.theme, 'light');
});
test('appearance initialization runs before the application entry point', () => {
  assert.ok(html.indexOf('<script>') < html.indexOf('src="/src/main.tsx"'));
});

const css = readFileSync(new URL('../frontend/src/themes.css', import.meta.url), 'utf8');
const tokens = Object.fromEntries([...css.matchAll(/(--[\w-]+):\s*(#[\da-f]{6});/gi)].map(match => [match[1], match[2]]));
function luminance(hex) {
  const values = [1, 3, 5].map(index => parseInt(hex.slice(index, index + 2), 16) / 255).map(value => value <= .04045 ? value / 12.92 : ((value + .055) / 1.055) ** 2.4);
  return values[0] * .2126 + values[1] * .7152 + values[2] * .0722;
}
test('primary and secondary dark text remain readable on shared surfaces', () => {
  for (const surface of ['--theme-bg-neutral-surface', '--theme-bg-neutral-page', '--theme-bg-neutral-tint']) {
    for (const text of ['--theme-fg-neutral-strong', '--theme-fg-neutral-muted']) {
      const a = luminance(tokens[text]), b = luminance(tokens[surface]);
      assert.ok((Math.max(a, b) + .05) / (Math.min(a, b) + .05) >= 4.5, `${text} on ${surface}`);
    }
  }
});
