"""Testa a transformacao do save em copias alocadas na VM do titulo."""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import frida

JS = r"""
const t=Process.enumerateModules().find(m=>m.name.startsWith('victory-image-b99f876b74d4a77f'));
const obj=t.base.add(0x79f7530).readPointer();
const transform=new NativeFunction(t.base.add(0x28d42f0),'uint32',['pointer','pointer'],'win64');
rpc.exports={
  run(hex,start,len) {
    const data=new Uint8Array(hex.match(/../g).map(h=>parseInt(h,16)));
    const buf=Memory.alloc(data.length+64);buf.writeByteArray(data);
    const span=Memory.alloc(16);span.writePointer(buf.add(start));span.add(8).writeU32(len);span.add(12).writeU32(len+32);
    const result=transform(obj,span);
    return {result,bytes:Array.from(new Uint8Array(buf.readByteArray(data.length)))};
  }
};
"""

def entropy(data: bytes) -> float:
    c=Counter(data)
    return -sum(v/len(data)*math.log2(v/len(data)) for v in c.values()) if data else 0

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--pid',type=int,required=True)
    ap.add_argument('--file',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    raw=a.file.read_bytes()
    if len(raw) < 0x190 or raw[:4] != b'ASAV':
        raise ValueError('expected an ASAV blob with a 0x170-byte header and 0x20-byte MAC')
    s=frida.attach(a.pid);sc=s.create_script(JS);sc.load()
    try:
        start,end=0x170,len(raw)-0x20
        result=sc.exports_sync.run(raw.hex(),start,end-start)
        out=bytes(result['bytes'])
        region=out[start:end]
        print(json.dumps({'result':hex(result['result']),
            'changed':sum(x!=y for x,y in zip(out,raw)),
            'entropy':round(entropy(region),3),'prefix':region[:32].hex()}),flush=True)
        a.out.write_bytes(out)
    finally:
        sc.unload();s.detach()

if __name__=='__main__':main()
