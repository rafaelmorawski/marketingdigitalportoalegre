"""Backtests walk-forward. Teste PRIMARIO (definido antes de rodar): modelo de frequencia encolhida
dentro da era 2 (alpha=2500, empirico-Bayes) vs uniforme, log-loss por concurso, de C1340 a C3093,
com p-valor por placebo (historicos uniformes simulados)."""
import sys, json, numpy as np, pandas as pd
from multiprocessing import Pool
df = pd.read_pickle(sys.argv[1]); OUT = sys.argv[2]; NPLAC = int(sys.argv[3])
D = df[[f'd{i}' for i in range(1,7)]].values.astype(int); conc = df.concurso.values; n=len(D)
X = np.zeros((n,60), dtype=np.float64); X[np.arange(n)[:,None], D-1] = 1
E1_END = int(np.where(conc==1139)[0][0])  # index of last era-1 draw
I_C1140 = E1_END+1; I_C1340 = int(np.where(conc==1340)[0][0]); I_C501 = int(np.where(conc==501)[0][0])
VARH = 6*0.1*0.9*54/59
rng0 = np.random.default_rng(12345)
TIE = rng0.random((n,60))*1e-6   # desempate aleatorio fixo
def pick_top(score, t, k=6):
    return np.argsort(-(score + TIE[t]))[:k]
def run_strats(X, t0, t1, era_start):
    n = len(X); cum = np.cumsum(X, axis=0)   # cum[t] = counts up to and including t
    def cnt_window(t, N):  # counts in draws [t-N, t-1]
        a = t-N
        return cum[t-1] - (cum[a-1] if a-1>=0 else 0)
    last_seen = np.full(60, -1); 
    # precompute last-seen at each t
    res = {}
    names = []
    for N in [10,25,50,100,300,500]: names += [f'quentes_{N}', f'frias_{N}']
    names += ['atrasadas','menos_atrasadas','repete_anterior','freq_acum_global','freq_acum_era','anti_freq_acum_era','exclui_anterior_aleatorio']
    hits = {k: [] for k in names}
    rng = np.random.default_rng(777)
    ls = np.full(60, -1)
    for t in range(0, t1):
        if t >= t0:
            y = X[t]
            for N in [10,25,50,100,300,500]:
                c = cnt_window(t, N)
                hits[f'quentes_{N}'].append(y[pick_top(c,t)].sum())
                hits[f'frias_{N}'].append(y[pick_top(-c,t)].sum())
            delay = (t-1) - ls
            hits['atrasadas'].append(y[pick_top(delay,t)].sum())
            hits['menos_atrasadas'].append(y[pick_top(-delay,t)].sum())
            hits['repete_anterior'].append(y[X[t-1]==1].sum())
            g = cum[t-1]; hits['freq_acum_global'].append(y[pick_top(g,t)].sum())
            es = era_start(t)
            ce = cum[t-1] - (cum[es-1] if es-1>=0 else 0)
            hits['freq_acum_era'].append(y[pick_top(ce,t)].sum())
            hits['anti_freq_acum_era'].append(y[pick_top(-ce,t)].sum())
            pool = np.where(X[t-1]==0)[0]; ch = rng.choice(pool, 6, replace=False)
            hits['exclui_anterior_aleatorio'].append(y[ch].sum())
        ls[X[t]==1] = t
    return {k: np.array(v) for k,v in hits.items()}
def era_start_real(t):
    return I_C1140 if t >= I_C1140 else 0
def summarize(h):
    T=len(h); m=h.mean(); se=np.sqrt(VARH/T); z=(m-0.6)/se
    dist=[int((h==k).sum()) for k in range(7)]
    return {'T':T,'media':float(m),'se_H0':float(se),'z':float(z),'dist':dist}
R = {'estrategias_global': {}, 'estrategias_era2': {}}
H = run_strats(X, I_C501, n, era_start_real)
print(f"== Estrategias C501..C{conc[-1]} (T={n-I_C501}) baseline 0.6, se={np.sqrt(VARH/(n-I_C501)):.4f}")
for k,h in H.items():
    s = summarize(h); R['estrategias_global'][k]=s
    print(f"{k:28s} media={s['media']:.4f} z={s['z']:+.2f} dist={s['dist']}")
# era 2 subset of same strategies
off = I_C1340 - I_C501
print(f"== Mesmas estrategias, so C1340..C{conc[-1]} (T={n-I_C1340}), se={np.sqrt(VARH/(n-I_C1340)):.4f}")
for k,h in H.items():
    s = summarize(h[off:]); R['estrategias_era2'][k]=s
    print(f"{k:28s} media={s['media']:.4f} z={s['z']:+.2f}")
# thirds stability for freq_acum_era in era2
h = H['freq_acum_era'][off:]; parts = np.array_split(h,3)
R['freq_acum_era_tercos'] = [float(p.mean()) for p in parts]
print("freq_acum_era (era2) por tercos:", [round(p.mean(),4) for p in parts])
# ---------- log-loss ----------
LU = -(6*np.log(0.1)+54*np.log(0.9))
def logloss_models(X, t0, era_s, alphas=(500,1000,2500,5000), halflives=(100,300,1000)):
    n=len(X); cum=np.cumsum(X,axis=0)
    out = {}
    for a in alphas:
        L=[]
        for t in range(t0,n):
            ce = cum[t-1] - (cum[era_s-1] if era_s-1>=0 else 0); m = t-era_s
            p = (ce + 0.1*a)/(m + a)
            y = X[t]; L.append(-(y*np.log(p)+(1-y)*np.log(1-p)).sum() - LU)
        out[f'era_alpha{a}'] = np.array(L)
    a=2500; L=[]
    for t in range(t0,n):
        p = (cum[t-1] + 0.1*a)/(t + a); y=X[t]; L.append(-(y*np.log(p)+(1-y)*np.log(1-p)).sum() - LU)
    out['global_alpha2500'] = np.array(L)
    for hl in halflives:
        lam = 0.5**(1/hl); w = np.zeros(60); W=0.0; L=[]
        for t in range(0,n):
            if t>=t0:
                a=500; p = (w + 0.1*a)/(W + a); y=X[t]
                L.append(-(y*np.log(p)+(1-y)*np.log(1-p)).sum() - LU)
            w = w*lam + X[t]; W = W*lam + 1
        out[f'decaimento_hl{hl}'] = np.array(L)
    return out
LL = logloss_models(X, I_C1340, I_C1140)
def plac(seed):
    rng=np.random.default_rng(seed)
    Ds = np.argsort(rng.random((n,60)),axis=1)[:,:6]
    Xs = np.zeros((n,60)); Xs[np.arange(n)[:,None], Ds]=1
    o = logloss_models(Xs, I_C1340, I_C1140)
    return {k: float(v.mean()) for k,v in o.items()}
with Pool(4) as pool:
    P = pool.map(plac, range(5000,5000+NPLAC))
R['logloss'] = {}
print(f"== Log-loss walk-forward C1340..C{conc[-1]} (delta vs uniforme, nats/concurso; negativo = melhor). Placebo n={NPLAC}")
for k,v in LL.items():
    null = np.array([p[k] for p in P])
    pval = (np.sum(null <= v.mean())+1)/(len(null)+1)
    R['logloss'][k] = {'delta_medio': float(v.mean()), 'se_emp': float(v.std()/np.sqrt(len(v))), 'nulo_media': float(null.mean()), 'nulo_p5': float(np.quantile(null,0.05)), 'p_placebo': float(pval), 'delta_total': float(v.sum())}
    print(f"{k:20s} delta={v.mean():+.5f} (total {v.sum():+.2f} nats) se={v.std()/np.sqrt(len(v)):.5f} | nulo media={null.mean():+.5f} p5={np.quantile(null,0.05):+.5f} | p_placebo={pval:.4f}")
json.dump(R, open(OUT,'w'), default=float, indent=0)
