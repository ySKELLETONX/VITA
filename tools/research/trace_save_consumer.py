"""Registra spans da verificacao do save e primeiro acesso apos o MAC."""
from __future__ import annotations

import argparse
import ctypes
import json
import time

import frida

JS = r"""
const t=Process.enumerateModules().find(m=>m.name.startsWith('victory-image-b99f876b74d4a77f'));
let n=0;
function addr(p) { const m=Process.findModuleByAddress(p);
  return m ? m.name+'+0x'+p.sub(m.base).toString(16) : p.toString(); }
function sample(p,n) { try { const b=new Uint8Array(p.readByteArray(Math.min(n,64)));
  return Array.from(b,x=>x.toString(16).padStart(2,'0')).join(''); } catch(e) { return null; } }
for (const [name,rva] of [['transform',0x28d42f0],['post_transform',0x28d4360]]) {
  let seen=0;
  Interceptor.attach(t.base.add(rva),{
    onEnter(a) {
      this.seq=++seen; this.span=a[1];
      try { this.ptr=this.span.readPointer();this.len=this.span.add(8).readU32(); }
      catch(e) { this.ptr=ptr(0);this.len=0; }
      if (this.seq<=4) send({kind:name+'_enter',seq:this.seq,ptr:this.ptr.toString(),len:this.len,
        prefix:this.ptr.isNull()?null:sample(this.ptr,this.len),stack:Thread.backtrace(this.context,Backtracer.ACCURATE).slice(0,8).map(addr)});
    },
    onLeave(r) {
      if (this.seq<=4) send({kind:name+'_leave',seq:this.seq,ret:r.toUInt32(),
        prefix:this.ptr.isNull()?null:sample(this.ptr,this.len)});
      if (name==='post_transform' && this.seq===1 && !this.ptr.isNull() && this.len>0x39000) {
        try { MemoryAccessMonitor.disable(); } catch(e) {}
        try { MemoryAccessMonitor.enable([
          {base:this.ptr,size:0x1000},
          {base:this.ptr.add(0x3a000),size:0x1000}
        ],{onAccess(d) { send({kind:'jsav_access',from:addr(d.from),
          address:d.address.toString(),op:d.operation,range:d.rangeIndex}); }});
        } catch(e) { send({kind:'jsav_monitor_error',error:String(e)}); }
      }
    }
  });
}
Interceptor.attach(t.base.add(0x28d4530),{
  onEnter(a) {
    this.span=a[1]; this.seq=++n; this.stack=Thread.backtrace(this.context,Backtracer.ACCURATE).slice(0,12).map(addr);
    try { this.ptr=this.span.readPointer(); this.len=this.span.add(8).readU32(); this.total=this.span.add(12).readU32(); }
    catch(e) { this.ptr=ptr(0); this.len=0; this.total=0; }
    send({kind:'mac_enter',seq:this.seq,span:this.span.toString(),ptr:this.ptr.toString(),len:this.len,total:this.total,stack:this.stack});
  },
  onLeave(ret) {
    send({kind:'mac_leave',seq:this.seq,ret:ret.toUInt32()&255});
    if (this.ptr.isNull() || this.len<0x100 || this.len>0x100000 || this.seq>1) return;
    try { MemoryAccessMonitor.enable([{base:this.ptr,size:Math.min(this.len,0x1000)}],{
      onAccess(d) { send({kind:'after_mac_access',from:addr(d.from),address:d.address.toString(),op:d.operation}); }
    }); } catch(e) { send({kind:'monitor_error',error:String(e)}); }
  }
});
send({kind:'ready'});
"""

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--pid',type=int,required=True)
    ap.add_argument('--out',required=True)
    a=ap.parse_args()
    k=ctypes.windll.kernel32
    h=k.OpenProcess(0x00100000,False,a.pid)
    if not h: raise OSError(a.pid)
    try:
        with open(a.out,'a',encoding='utf-8') as f:
            def on(msg,_):
                p=msg.get('payload') if msg['type']=='send' else {'kind':'error','error':msg.get('description')}
                p['t']=round(time.time(),2)
                f.write(json.dumps(p)+'\n');f.flush()
                print(json.dumps(p),flush=True)
            s=frida.attach(a.pid);sc=s.create_script(JS);sc.on('message',on);sc.load()
            while k.WaitForSingleObject(h,1000)==0x102: pass
    finally:
        k.CloseHandle(h)

if __name__=='__main__': main()
