"""Placebo Monte Carlo: históricos simulados uniformes com o mesmo tamanho; distribuição nula de cada estatística."""
import sys, os, json, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy import stats
df = pd.read_pickle(sys.argv[1]); OUT = sys.argv[2]; NSIM = int(sys.argv[3])
D_obs = df[[f'd{i}' for i in range(1,7)]].values.astype(int)
n = len(D_obs); conc = df.concurso.values
n1 = int((conc<=1139).sum())
fac = 54/59
def onehot(D):
    X = np.zeros((len(D),60), dtype=np.float32)
    X[np.arange(len(D))[:,None], D-1] = 1
    return X
def X2c(X):
    O = X.sum(0); m = len(X); E = 0.1*m
    return float(((O-E)**2/E).sum()/fac)
def stats_of(D):
    X = onehot(D)
    s = {}
    O = X.sum(0); m=len(X); z = (O-0.1*m)/np.sqrt(m*0.09)
    s['X2c_total'] = X2c(X); s['max_abs_z'] = float(np.abs(z).max())
    s['X2c_era1'] = X2c(X[:n1]); s['X2c_era2'] = X2c(X[n1:])
    h = n//2; s['rho_metades'] = float(stats.spearmanr(X[:h].sum(0), X[h:].sum(0))[0])
    e2 = X[n1:]; h2 = len(e2)//2
    s['rho_era2_metades'] = float(stats.spearmanr(e2[:h2].sum(0), e2[h2:].sum(0))[0])
    e1 = X[:n1]; h1 = len(e1)//2
    s['rho_era1_metades'] = float(stats.spearmanr(e1[:h1].sum(0), e1[h1:].sum(0))[0])
    z2 = (e2.sum(0)-0.1*len(e2))/np.sqrt(len(e2)*0.09); s['max_z_era2'] = float(z2.max()); s['min_z_era2']=float(z2.min()); s['max_abs_z_era2']=float(np.abs(z2).max())
    s['max_z_total']=float(z.max()); s['min_z_total']=float(z.min())
    # media das correlacoes entre 4 sub-blocos da era 2
    q = np.array_split(np.arange(len(e2)),4); Ob=[e2[ix].sum(0) for ix in q]
    s['rho_era2_4blocos'] = float(np.mean([stats.spearmanr(Ob[a],Ob[b])[0] for a in range(4) for b in range(a+1,4)]))
    P = X.T @ X; iu = np.triu_indices(60,1); pc = P[iu]
    s['par_max'] = float(pc.max()); s['par_min'] = float(pc.min())
    Ds = np.sort(D,1)
    idx = []
    for a in range(6):
        for b in range(a+1,6):
            for c in range(b+1,6):
                idx.append(Ds[:,a]*3721 + Ds[:,b]*61 + Ds[:,c])
    tc = np.bincount(np.concatenate(idx), minlength=61**3)
    s['trio_max'] = float(tc.max()); s['trios_nunca'] = float(34220 - (tc>0).sum())
    Ov = X @ X.T; iu2 = np.triu_indices(m,1); ov = Ov[iu2]
    s['ov4'] = float((ov==4).sum()); s['ov5'] = float((ov==5).sum()); s['ov6'] = float((ov==6).sum())
    s['ov_media'] = float(ov.mean())
    # lag-1 repetition
    rep = (X[1:]*X[:-1]).sum(1); s['rep1_media'] = float(rep.mean()); s['rep1_n2mais'] = float((rep>=2).sum())
    s['rep1_n2mais_era1'] = float((rep[:n1-1]>=2).sum()); s['rep1_n2mais_era2'] = float((rep[n1:]>=2).sum())
    for L in [2,3]:
        rL = (X[L:]*X[:-L]).sum(1); s[f'rep{L}_n2mais'] = float((rL>=2).sum())
    # gaps & max delay
    last = np.full(60,-1); maxrun = np.zeros(60,int); first = np.full(60,-1)
    for t in range(m):
        for d in D[t]:
            i=d-1
            if last[i]>=0: maxrun[i] = max(maxrun[i], t-last[i]-1)
            else: maxrun[i] = max(maxrun[i], t); first[i]=t
            last[i]=t
    cur = (m-1)-last; maxrun = np.maximum(maxrun, cur)
    s['atraso_max_global'] = float(maxrun.max()); s['atraso_atual_max'] = float(cur.max())
    # cycles
    seen=set(); L=[]; st=0
    for t in range(m):
        seen |= set(D[t].tolist())
        if len(seen)==60: L.append(t-st+1); seen=set(); st=t+1
    s['ciclo_media'] = float(np.mean(L)); s['ciclo_max'] = float(np.max(L)); s['n_ciclos'] = float(len(L))
    return s
def sim(seed):
    rng = np.random.default_rng(seed)
    D = np.argsort(rng.random((n,60)), axis=1)[:,:6] + 1
    return stats_of(D)
if __name__ == '__main__':
    obs = stats_of(D_obs)
    with Pool(4) as pool:
        sims = pool.map(sim, range(1000, 1000+NSIM), chunksize=5)
    keys = list(obs)
    R = {}
    for k in keys:
        arr = np.array([s[k] for s in sims])
        R[k] = {'obs': obs[k], 'media_nula': float(arr.mean()), 'p5': float(np.quantile(arr,0.05)), 'p95': float(np.quantile(arr,0.95)),
                'p_sup': float((np.sum(arr>=obs[k])+1)/(len(arr)+1)), 'p_inf': float((np.sum(arr<=obs[k])+1)/(len(arr)+1))}
        print(f"{k:20s} obs={obs[k]:10.3f} nula media={arr.mean():10.3f} [p5={np.quantile(arr,0.05):.3f}, p95={np.quantile(arr,0.95):.3f}] P(>=obs)={R[k]['p_sup']:.4f} P(<=obs)={R[k]['p_inf']:.4f}")
    R['_nsim'] = NSIM
    json.dump(R, open(OUT,'w'), indent=0)
