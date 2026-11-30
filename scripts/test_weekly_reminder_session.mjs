import { test } from 'node:test';
import assert from 'node:assert/strict';
import { weeklyReminderLoginKey } from '../frontend/src/weeklyReminderSession.ts';
const token=(session_id,exp)=>`header.${Buffer.from(JSON.stringify({session_id,exp})).toString('base64url')}.signature`;
test('refreshing access tokens does not count as another login',()=>{
  assert.equal(weeklyReminderLoginKey('alice',token('session-a',1)),weeklyReminderLoginKey('alice',token('session-a',2)));
});
test('another login or another user receives a separate snooze key',()=>{
  assert.notEqual(weeklyReminderLoginKey('alice',token('session-a',1)),weeklyReminderLoginKey('alice',token('session-b',1)));
  assert.notEqual(weeklyReminderLoginKey('alice',token('session-a',1)),weeklyReminderLoginKey('bob',token('session-a',1)));
});
test('keys contain no access token and tolerate older session metadata',()=>{
  const jwt=token('session-a',1);
  assert.equal(weeklyReminderLoginKey('alice',jwt),'alice:session-a');
  assert.equal(weeklyReminderLoginKey('alice','bad','2026-11-30'),'alice:2026-11-30');
});
