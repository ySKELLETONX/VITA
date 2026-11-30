"""Localiza deslocamentos RIP-relative para um RVA em secoes executaveis."""
import argparse

import numpy as np
import pefile


def main():
    p=argparse.ArgumentParser()
    p.add_argument('exe')
    p.add_argument('rva',type=lambda x:int(x,0))
    a=p.parse_args()
    pe=pefile.PE(a.exe,fast_load=True)
    raw=pe.__data__
    for section in pe.sections:
        if not section.Characteristics & 0x20000000: continue
        begin=section.PointerToRawData
        n=section.SizeOfRawData
        for off in range(0,n,1<<20):
            data=raw[begin+off:begin+min(n,off+(1<<20)+3)]
            if len(data)<4: continue
            disp=np.ndarray((len(data)-3,),dtype='<i4',buffer=data,strides=(1,))
            sites=np.arange(len(disp),dtype=np.int64)+section.VirtualAddress+off+4
            for i in np.flatnonzero(sites+disp==a.rva):
                rva=section.VirtualAddress+off+int(i)
                print(hex(rva),raw[begin+off+int(i)-4:begin+off+int(i)+8].hex())


if __name__=='__main__':main()
