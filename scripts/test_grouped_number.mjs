import test from 'node:test';
import assert from 'node:assert/strict';
import {groupNumber,ungroupNumber,groupedCaret} from '../frontend/src/groupedNumber.mjs';
test('GP amounts round-trip without changing the numeric value sent to the API',()=>{
 for(const value of ['', '0','1','999','1000','1234567','1000000000000'])assert.equal(ungroupNumber(groupNumber(value)),value);
 assert.equal(groupNumber('1234567'),'1.234.567');
 assert.equal(Number(ungroupNumber('50.000')),50000);
 assert.equal(Number(ungroupNumber('1.000.000.000.001')),1000000000001); // Preserve overflow so the existing limit can reject it.
 assert.equal(ungroupNumber('0001234'),'1234');
 assert.equal(ungroupNumber('1\u00a0234\u202f567'),'1234567');
});
test('Pasting decimals, negative prices or exponent notation cannot silently change their value',()=>{
 for(const text of ['1,50','-500','1e6','R$ 500','Infinity'])assert.equal(ungroupNumber(text),null);
});
test('Editing in the middle preserves the caret relative to digits, not thousands separators',()=>{
 assert.equal(groupedCaret('12.345',2),2);
 assert.equal(groupedCaret('1.234.567',4),5);
 assert.equal(groupedCaret('1.234.567',0),0);
 assert.equal(groupedCaret('',3),0);
});
