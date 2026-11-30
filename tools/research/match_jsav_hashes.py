"""Confronta hashes de blocos JSAV com strings ASCII da build original."""
import argparse
import json
import re

import pefile


def joaat(s: bytes) -> int:
    h=0
    for c in s.lower():
        h=(h+c)&0xffffffff
        h=(h+(h<<10))&0xffffffff
        h^=h>>6
    h=(h+(h<<3))&0xffffffff
    h^=h>>11
    return (h+(h<<15))&0xffffffff


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--exe',required=True)
    p.add_argument('--blocks',required=True)
    a=p.parse_args()
    rows=json.load(open(a.blocks,encoding='utf-8'))
    hashes={int(r['hash'],16) for r in rows}
    pe=pefile.PE(a.exe,fast_load=True)
    seen={}
    for sec in pe.sections:
        if not sec.Name.startswith((b'.rdata',b'.data')): continue
        data=pe.__data__[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData]
        for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_]{2,80}',data):
            word=m.group()
            if word in seen: continue
            seen[word]=True
            h=joaat(word)
            if h in hashes: print(f'{h:08x} {word.decode("ascii")} rva={sec.VirtualAddress+m.start():#x}')
    print(f'scanned {len(seen)} unique words')


if __name__=='__main__':main()
