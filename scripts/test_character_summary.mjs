import {test} from 'node:test';
import assert from 'node:assert/strict';
import {characterSummary,cardFileName,cardText} from '../frontend/src/characterSummary.mjs';
test('share snapshot excludes account identifiers and caps surplus kills',()=>{const s=characterSummary({name:'Áurea',email:'private@example.org',owner_id:7,validKills:130,requiredKills:100,completed:6,totalCreatures:5,inProgress:8});assert.equal(s.validKills,100);assert.equal(s.bestiaryPercent,100);assert.equal(s.completed,5);assert.equal(s.inProgress,0);assert.equal('email' in s,false);assert.equal('owner_id' in s,false)});
test('unavailable quest data remains unknown and empty catalog is finite',()=>{const s=characterSummary({});assert.equal(s.questsCompleted,null);assert.equal(s.bestiaryPercent,0);assert.equal(s.validKills,0)});
test('export filenames are portable and text truncates safely',()=>{assert.equal(cardFileName('Áurea / Kina','2026-12-05T12:00:00Z'),'tibia-tracker-aurea-kina-2026-12-05.png');assert.equal(cardText('abcd',3),'ab…')});
