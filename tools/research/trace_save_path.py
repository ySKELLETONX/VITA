"""Correlaciona a carga XGameSave com o caminho de save do titulo.

Somente observacao, no perfil isolado. RVAs da build e95020b2...; os dois
offsets da HLE valem para victory.exe diag de 27/11/2026.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import time

import frida


JS = r"""
const title = Process.enumerateModules().find(m => m.name.startsWith('victory-image-b99f876b74d4a77f'));
const host = Process.getModuleByName('victory.exe');
const counts = {};
function where(p) {
  const m = Process.findModuleByAddress(p);
  return m ? {module:m.name, rva:'0x'+p.sub(m.base).toString(16)} : {address:p.toString()};
}
function emit(kind, data) { send(Object.assign({kind}, data)); }
function blobs(kind, out, count, caller) {
  if (out.isNull() || count.isNull()) return;
  let n;
  try { n = count.readU32(); } catch (e) { return; }
  if (n > 32) { emit('bad_count', {source:kind, count:n}); return; }
  for (let i=0; i<n; i++) {
    try {
      const e = out.add(i*24), name=e.readPointer().readCString(), size=e.add(8).readU32();
      const p=e.add(16).readPointer();
      const prefix = size ? Array.from(new Uint8Array(p.readByteArray(Math.min(size,32))),
        b=>b.toString(16).padStart(2,'0')).join('') : '';
      emit('blob', {source:kind, caller:where(caller), name, size, prefix});
    } catch(e) { emit('blob_error',{source:kind, error:String(e)}); }
  }
}
for (const [name,rva,outIndex,countIndex] of [
  ['read_result',0x1cb2e0,3,4], ['read_blobs',0x1ca460,5,3]]) {
  Interceptor.attach(host.base.add(rva), {
    onEnter(a) { this.out=a[outIndex]; this.count=a[countIndex]; this.caller=this.returnAddress; },
    onLeave(ret) { if (ret.toInt32() >= 0) blobs(name,this.out,this.count,this.caller); }
  });
}
for (const [name,rva] of [
  ['save_read',0x28d3410], ['parse_header',0x28d0450],
  ['load_slot',0x28d4950], ['verify_mac',0x28d4530],
  ['aes_block_decrypt',0x216200a]]) {
  counts[name]=0;
  Interceptor.attach(title.base.add(rva), {
    onEnter(a) {
      const n=++counts[name];
      if (n<=8) emit('title_enter',{name,n,caller:where(this.returnAddress),
        args:[a[0].toString(),a[1].toString(),a[2].toString()]});
    }
  });
}
setInterval(()=>emit('counts',{counts}),15000);
emit('ready',{title: title.name, base:title.base.toString()});
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    k32 = ctypes.windll.kernel32
    handle = k32.OpenProcess(0x00100000, False, a.pid)
    if not handle:
        raise OSError(f"cannot open process {a.pid}")
    try:
        with open(a.out, "a", encoding="utf-8") as log:
            def on(msg, _):
                row = msg.get("payload") if msg["type"] == "send" else {"kind": "error", "error": msg.get("description")}
                row["t"] = round(time.time(), 2)
                log.write(json.dumps(row, ensure_ascii=False) + "\n")
                log.flush()
                if row["kind"] != "counts":
                    print(json.dumps(row, ensure_ascii=False), flush=True)
            session = frida.attach(a.pid)
            script = session.create_script(JS)
            script.on("message", on)
            script.load()
            while k32.WaitForSingleObject(handle, 1000) == 0x102:
                pass
    finally:
        k32.CloseHandle(handle)


if __name__ == "__main__":
    main()
