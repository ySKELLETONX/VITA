"""Inventaria os blocos de codigo e de script de um JSAV v3 descompactado."""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path


def parse(raw: bytes):
    if raw[:4] != b'JSAV' or struct.unpack_from('<I',raw,4)[0] != 3:
        raise ValueError('expected JSAV v3')
    code_count,script_count=struct.unpack_from('<2I',raw,8)
    if code_count+script_count>10000: raise ValueError('unreasonable entry count')
    rows=[]
    for i in range(code_count+script_count):
        h,flags,extra,off,size=struct.unpack_from('<5I',raw,16+i*20)
        if off+size>len(raw): raise ValueError(f'entry {i} outside file')
        payload=raw[off:off+size]
        try: parsed=json.loads(payload)
        except (UnicodeDecodeError,json.JSONDecodeError) as e:
            raise ValueError(f'entry {i} invalid JSON at {off:#x}: {e}') from e
        rows.append({'group':'code' if i<code_count else 'script','index':i,'hash':f'{h:08x}',
                     'flags':flags,'extra':extra,'offset':off,'size':size,'data':parsed})
    return rows


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--file',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    rows=parse(a.file.read_bytes())
    a.out.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    for r in rows:
        print(f"{r['group']:6} {r['index']:02d} {r['hash']} {r['size']:6} {str(r['data'])[:100]}")


if __name__=='__main__':main()
