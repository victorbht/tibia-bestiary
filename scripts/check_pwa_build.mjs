import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const root=new URL('../frontend/dist/',import.meta.url);
const worker=readFileSync(new URL('sw.js',root),'utf8');
const files=JSON.parse(worker.match(/const FILES = (\[[^\n]+\]);/)[1]);
assert(files.includes('/offline.html'));
assert(!files.includes('/')&&!files.includes('/index.html'));
for(const file of files){assert(!file.includes('?'));assert(existsSync(new URL(file.slice(1),root)),`Missing precached file: ${file}`)}
const offline=readFileSync(new URL('offline.html',root),'utf8');
for(const match of offline.matchAll(/(?:src|href)="(\/assets\/[^\"]+)"/g))assert(files.includes(match[1]),`Offline dependency not precached: ${match[1]}`);
assert(!files.some(file=>/\/assets\/main-/.test(file)));
assert(readFileSync(new URL('index.html',root),'utf8').includes('/manifest.webmanifest'));
console.log(`PWA build verified: ${files.length} static resources; account routes and main HTML excluded.`);
