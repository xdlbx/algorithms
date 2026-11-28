import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {sort,sortBigIntReference} from '../../../../javascript/index.mjs';

const root=process.argv[2];
function read(file,n) {
  const raw=readFileSync(join(root,file));
  assert.equal(raw.length,8*n);
  const words=new BigUint64Array(n);
  for(let i=0;i<n;i++) words[i]=raw.readBigUInt64LE(8*i);
  return words;
}
console.log('language,method,family,n,route,verified_words');
for(const row of readFileSync(join(root,'manifest.csv'),'utf8').trim().split(/\r?\n/).slice(1)){
  const [family,count,file,ref]=row.split(','), n=Number(count);
  const original=read(file,n), expected=read(ref,n);
  for(const [method,f] of [['number-lane-mean-width',sort],['mean-width-pair-sort',sortBigIntReference]]){
    const keys=original.slice(),route=f(keys);
    assert.deepEqual(keys,expected);
    console.log(['JavaScript',method,family,n,route,n].join(','));
  }
}
