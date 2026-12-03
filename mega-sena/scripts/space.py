"""Espaço completo C(60,6): enumeração exata e atributos vetorizados."""
import os, numpy as np, itertools, time
from math import comb
N_ALL = comb(60,6)
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache')
PRIMES = {2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59}
FIB = {1,2,3,5,8,13,21,34,55}
def lut(pred):
    a = np.zeros(61, dtype=np.uint8)
    for n in range(1,61): a[n] = 1 if pred(n) else 0
    return a
LUT = {
 'par': lut(lambda n: n%2==0),
 'baixa': lut(lambda n: n<=30),
 'ate31': lut(lambda n: n<=31),
 'primo': lut(lambda n: n in PRIMES),
 'fib': lut(lambda n: n in FIB),
 'mult3': lut(lambda n: n%3==0),
 'mult5': lut(lambda n: n%5==0),
 'moldura': lut(lambda n: ((n-1)//10) in (0,5) or ((n-1)%10) in (0,9)),
}
def combos():
    p = os.path.join(CACHE, 'combos.npy')
    if os.path.exists(p):
        return np.load(p, mmap_mode='r')
    t=time.time()
    it = itertools.chain.from_iterable(itertools.combinations(range(1,61),6))
    C = np.fromiter(it, dtype=np.uint8, count=N_ALL*6).reshape(N_ALL,6)
    np.save(p, C); print(f"[space] enumerated {N_ALL} in {time.time()-t:.1f}s")
    return C
def features(C):
    """Return dict of feature arrays for combos array C (n,6) uint8 sorted."""
    C = np.asarray(C)
    f = {}
    f['soma'] = C.astype(np.int16).sum(1)
    for k,l in LUT.items():
        f[k] = l[C].sum(1, dtype=np.int8)
    d = np.diff(C.astype(np.int16), axis=1)
    f['consec'] = (d==1).sum(1, dtype=np.int8)
    # longest consecutive run length (1..6)
    run = np.ones(len(C), dtype=np.int8); best = np.ones(len(C), dtype=np.int8)
    for j in range(5):
        run = np.where(d[:,j]==1, run+1, 1).astype(np.int8); best = np.maximum(best, run)
    f['maior_seq'] = best
    f['amplitude'] = (C[:,5].astype(np.int16)-C[:,0])
    f['menor'] = C[:,0].astype(np.int16); f['maior'] = C[:,5].astype(np.int16)
    f['gap_max'] = d.max(1).astype(np.int16); f['gap_min'] = d.min(1).astype(np.int16)
    dec = ((C.astype(np.int16)-1)//10)
    cnt = np.stack([(dec==k).sum(1) for k in range(6)], axis=1).astype(np.int8)
    f['linhas_distintas'] = (cnt>0).sum(1, dtype=np.int8)
    f['linha_max'] = cnt.max(1).astype(np.int8)
    fin = (C % 10)
    fc = np.stack([(fin==k).sum(1) for k in range(10)], axis=1).astype(np.int8)
    f['finais_distintos'] = (fc>0).sum(1, dtype=np.int8)
    f['final_max'] = fc.max(1).astype(np.int8)
    col = (C.astype(np.int16)-1)%10; row = dec
    q = (row>=3).astype(np.int8)*2 + (col>=5).astype(np.int8)
    qc = np.stack([(q==k).sum(1) for k in range(4)], axis=1).astype(np.int8)
    f['quadrantes_distintos'] = (qc>0).sum(1, dtype=np.int8)
    f['quadrante_max'] = qc.max(1).astype(np.int8)
    # decade pattern code: sorted counts desc as string key later (store code int)
    sc = -np.sort(-cnt.astype(np.int32), axis=1)
    f['padrao_linhas'] = (sc[:,0]*100000 + sc[:,1]*10000 + sc[:,2]*1000 + sc[:,3]*100 + sc[:,4]*10 + sc[:,5]).astype(np.int32)
    return f
def dist(arr):
    v, c = np.unique(arr, return_counts=True)
    return {int(a): int(b) for a,b in zip(v,c)}
if __name__ == '__main__':
    import json, sys
    t=time.time(); C = combos(); print("combos", C.shape, f"{time.time()-t:.1f}s")
    out = {}
    B = 5_000_000
    acc = {}
    for i in range(0, len(C), B):
        f = features(C[i:i+B])
        for k,a in f.items():
            dd = dist(a)
            for kk,vv in dd.items(): acc.setdefault(k,{}).setdefault(kk,0); acc[k][kk]+=vv
        print(i, f"{time.time()-t:.1f}s", flush=True)
    for k in acc: assert sum(acc[k].values())==N_ALL, k
    json.dump(acc, open(sys.argv[1],'w'), indent=0)
    print("done", f"{time.time()-t:.1f}s")
