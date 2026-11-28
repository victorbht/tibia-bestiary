import { test } from 'node:test';
import assert from 'node:assert/strict';
import { matchesNpcBuyer, djinnLabel, preferredNpcGroup } from '../frontend/src/npcGroups.ts';

test('green djinn are grouped and filtered together', () => {
  for (const name of ['Alesar', 'Yaman', ' ALESAR ']) {
    assert.equal(matchesNpcBuyer([name], 'djinn_green'), true);
    assert.equal(matchesNpcBuyer([name], 'djinn_blue'), false);
    assert.equal(preferredNpcGroup([name]), 'Djinn verdes · Alesar / Yaman');
  }
});
test('blue djinn accept both apostrophe styles and case differences', () => {
  for (const name of ["Nah'Bob", 'nah’bob', 'Haroun']) {
    assert.equal(matchesNpcBuyer([name], 'djinn_blue'), true);
    assert.equal(matchesNpcBuyer([name], 'djinn_green'), false);
    assert.equal(preferredNpcGroup([name]), 'Djinn azuis · Nah’Bob / Haroun');
  }
});
test('items with both factions remain a single shared group', () => {
  assert.equal(preferredNpcGroup(['Yaman', 'Haroun']), 'Djinn verdes ou azuis');
  assert.equal(matchesNpcBuyer(['Yaman', 'Haroun'], 'djinn_green'), true);
  assert.equal(matchesNpcBuyer(['Yaman', 'Haroun'], 'djinn_blue'), true);
});
test('missing buyers are never assigned an unconfirmed faction', () => {
  assert.equal(djinnLabel(['Yasir']), '');
  assert.equal(matchesNpcBuyer(undefined, 'djinn_green'), false);
  assert.equal(preferredNpcGroup(undefined), 'Sem comprador NPC confirmado');
  assert.equal(preferredNpcGroup(['Yasir']), 'Yasir');
});
test('a known best-price djinn takes priority over generic buyers without inventing new ones', () => {
  assert.equal(preferredNpcGroup(['Yasir', 'Alesar']), 'Djinn verdes · Alesar / Yaman');
  assert.equal(preferredNpcGroup(['Flint']), 'Flint');
  assert.equal(matchesNpcBuyer(['Alesar', 'Yaman'], 'Alesar'), true);
});
