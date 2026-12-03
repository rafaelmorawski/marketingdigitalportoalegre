import sys, os, json, numpy as np, pandas as pd
from math import comb
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from space import features, N_ALL
df = pd.read_pickle(sys.argv[1]); TH = json.load(open(sys.argv[2])); OUT = sys.argv[3]
D = df[[f'd{i}' for i in range(1,7)]].values.astype(np.uint8)
n = len(D); conc = df.concurso.values
F = features(D)
R = {'atributos': {}}
def chi_merge(obs, exp, min_e=5.0):
    # merge adjacent bins (in order) until expected >= min_e
    o2=[]; e2=[]; co=0; ce=0
    for o,e in zip(obs,exp):
        co+=o; ce+=e
        if ce>=min_e: o2.append(co); e2.append(ce); co=0; ce=0
    if ce>0:
        if e2: o2[-1]+=co; e2[-1]+=ce
        else: o2.append(co); e2.append(ce)
    o2=np.array(o2,float); e2=np.array(e2,float)
    X2=((o2-e2)**2/e2).sum(); dfree=len(o2)-1
    return X2, dfree, stats.chi2.sf(X2, dfree) if dfree>0 else np.nan
def compare(name, values, sel=None):
    th = {int(k):v for k,v in TH[name].items()}
    keys = sorted(th)
    v = values if sel is None else values[sel]
    m = len(v)
    obs = np.array([np.sum(v==k) for k in keys]); exp = np.array([th[k]/N_ALL*m for k in keys])
    X2, dfree, p = chi_merge(obs, exp)
    mean_t = sum(k*th[k] for k in keys)/N_ALL
    return {'chaves': keys, 'obs': obs.tolist(), 'pct_obs': (obs/m*100).round(2).tolist(), 'pct_teor': (exp/m*100).round(3).tolist(),
            'media_obs': float(np.mean(v)), 'media_teor': mean_t, 'X2': X2, 'gl': dfree, 'p': p, 'n': int(m)}
era1 = conc <= 1139; era2 = conc >= 1140
names = ['par','baixa','ate31','primo','fib','mult3','mult5','moldura','consec','maior_seq','linhas_distintas','linha_max',
         'finais_distintos','final_max','quadrantes_distintos','quadrante_max','gap_min','padrao_linhas']
for nm in names:
    r = compare(nm, F[nm]); r1 = compare(nm, F[nm], era1); r2 = compare(nm, F[nm], era2)
    R['atributos'][nm] = {'total': r, 'era1': {k:r1[k] for k in ['X2','gl','p','media_obs']}, 'era2': {k:r2[k] for k in ['X2','gl','p','media_obs']}}
    print(f"{nm:22s} media obs={r['media_obs']:.3f} teor={r['media_teor']:.3f}  X2={r['X2']:.1f} gl={r['gl']} p={r['p']:.3f} | era1 p={r1['p']:.3f} era2 p={r2['p']:.3f}")
# continuous-ish: soma, amplitude, menor, maior, gap_max -> bins by theoretical deciles
def compare_cont(name, values, nb=10, sel=None):
    th = {int(k):v for k,v in TH[name].items()}; keys = np.array(sorted(th)); w = np.array([th[k] for k in keys])/N_ALL
    cdf = np.cumsum(w)
    cuts = [keys[np.searchsorted(cdf, q)] for q in np.arange(1,nb)/nb]
    cuts = sorted(set(cuts))
    v = values if sel is None else values[sel]; m=len(v)
    edges = [-1e9]+[c+0.5 for c in cuts]+[1e9]
    obs = np.histogram(v, bins=edges)[0]
    pe = np.array([w[(keys>edges[i])&(keys<edges[i+1])].sum() for i in range(len(edges)-1)])
    exp = pe*m; X2 = ((obs-exp)**2/exp).sum(); dfree=len(obs)-1; p=stats.chi2.sf(X2,dfree)
    mean_t = (keys*w).sum(); sd_t = np.sqrt(((keys-mean_t)**2*w).sum())
    q = {qq: int(keys[np.searchsorted(cdf, qq)]) for qq in [0.01,0.05,0.1,0.25,0.5,0.75,0.9,0.95,0.99]}
    qo = {qq: float(np.quantile(v, qq)) for qq in [0.01,0.05,0.1,0.25,0.5,0.75,0.9,0.95,0.99]}
    return {'cortes': [int(c) for c in cuts], 'obs': obs.tolist(), 'esp': exp.round(1).tolist(), 'X2': X2, 'gl': dfree, 'p': p,
            'media_obs': float(np.mean(v)), 'media_teor': float(mean_t), 'dp_obs': float(np.std(v)), 'dp_teor': float(sd_t),
            'quantis_teor': q, 'quantis_obs': qo, 'min_obs': int(np.min(v)), 'max_obs': int(np.max(v))}
for nm in ['soma','amplitude','menor','maior','gap_max']:
    r = compare_cont(nm, F[nm]); r1 = compare_cont(nm, F[nm], sel=era1); r2 = compare_cont(nm, F[nm], sel=era2)
    R['atributos'][nm] = {'total': r, 'era1': {k:r1[k] for k in ['X2','gl','p','media_obs']}, 'era2': {k:r2[k] for k in ['X2','gl','p','media_obs']}}
    print(f"{nm:10s} media obs={r['media_obs']:.2f} teor={r['media_teor']:.2f} dp obs={r['dp_obs']:.2f} teor={r['dp_teor']:.2f} X2={r['X2']:.1f} gl={r['gl']} p={r['p']:.3f} | era1 p={r1['p']:.3f} era2 p={r2['p']:.3f} min={r['min_obs']} max={r['max_obs']}")
print("soma quantis teor:", R['atributos']['soma']['total']['quantis_teor'])
# fine-grained sum faixas (para o projeto)
th = {int(k):v for k,v in TH['soma'].items()}
faixas = [(21,100),(101,120),(121,140),(141,160),(161,180),(181,200),(201,220),(221,240),(241,260),(261,345)]
R['soma_faixas'] = []
for a,b in faixas:
    pt = sum(v for k,v in th.items() if a<=k<=b)/N_ALL
    po = float(np.mean((F['soma']>=a)&(F['soma']<=b)))
    R['soma_faixas'].append({'faixa': f'{a}-{b}', 'pct_teor': pt*100, 'pct_obs': po*100, 'n_obs': int(((F['soma']>=a)&(F['soma']<=b)).sum())})
    print(f"soma {a}-{b}: teor={pt*100:.2f}% obs={po*100:.2f}%")
# padrao_linhas decode
pl = R['atributos']['padrao_linhas']['total']
print("padroes linhas:", list(zip(pl['chaves'], pl['pct_obs'], pl['pct_teor'])))
# ---------- order statistics (posicionais) ----------
R['posicionais'] = []
for k in range(1,7):
    vals = D[:,k-1].astype(int)
    pmf = np.array([comb(v-1,k-1)*comb(60-v,6-k)/comb(60,6) for v in range(1,61)])
    mean_t = (np.arange(1,61)*pmf).sum()
    obs = np.array([np.sum(vals==v) for v in range(1,61)]); exp = pmf*n
    X2, dfree, p = chi_merge(obs, exp)
    R['posicionais'].append({'pos': k, 'media_obs': float(vals.mean()), 'media_teor': float(mean_t), 'moda_teor': int(np.argmax(pmf)+1), 'X2': X2, 'gl': dfree, 'p': p})
    print(f"Bola{k} (ordenada): media obs={vals.mean():.2f} teor={mean_t:.2f} X2={X2:.1f} gl={dfree} p={p:.3f}")
# ---------- testes seriais ----------
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf
R['serial'] = {}
for nm in ['soma','par','baixa','consec','amplitude','primo']:
    s = F[nm].astype(float)
    ac = acf(s, nlags=10, fft=True)[1:]
    lb = acorr_ljungbox(s, lags=[5,10,20], return_df=True)
    # runs test above/below median
    med = np.median(s); b = s[s!=med] > med
    runs = 1 + np.sum(b[1:]!=b[:-1]); n1=b.sum(); n2=len(b)-n1
    mu = 2*n1*n2/(n1+n2)+1; var = 2*n1*n2*(2*n1*n2-n1-n2)/((n1+n2)**2*(n1+n2-1))
    zr = (runs-mu)/np.sqrt(var); pr = 2*stats.norm.sf(abs(zr))
    R['serial'][nm] = {'acf_1a10': ac.round(4).tolist(), 'LB_p_5': float(lb.lb_pvalue.iloc[0]), 'LB_p_10': float(lb.lb_pvalue.iloc[1]), 'LB_p_20': float(lb.lb_pvalue.iloc[2]),
                       'runs_z': float(zr), 'runs_p': float(pr), 'limite_acf_95': 1.96/np.sqrt(n)}
    print(f"serial {nm}: acf1={ac[0]:+.4f} acf2={ac[1]:+.4f} LB p(5)={lb.lb_pvalue.iloc[0]:.3f} p(10)={lb.lb_pvalue.iloc[1]:.3f} p(20)={lb.lb_pvalue.iloc[2]:.3f} runs z={zr:+.2f} p={pr:.3f}")
# ---------- digitos (dois globos?) ----------
X = np.zeros((n,61), dtype=np.int8)
for j in range(6): X[np.arange(n), D[:,j]] = 1
X = X[:,1:]
fac = 54/59
def digit_tests(sel, label):
    O = X[sel].sum(0); m = sel.sum()
    tens = np.array([(d%60)//10 for d in range(1,61)])  # 60 -> 0
    units = np.array([d%10 for d in range(1,61)])
    res = {}
    for nmg, g, G in [('dezena_globo', tens, 6), ('unidade', units, 10)]:
        Og = np.array([O[g==k].sum() for k in range(G)]); Eg = np.array([m*6*(g==k).sum()/60 for k in range(G)])
        X2 = ((Og-Eg)**2/Eg).sum()/fac; p = stats.chi2.sf(X2, G-1)
        res[nmg] = {'obs': Og.tolist(), 'esp': Eg.round(1).tolist(), 'z': ((Og-Eg)/np.sqrt(Eg*fac)).round(2).tolist(), 'X2c': X2, 'gl': G-1, 'p': p}
        print(f"{label} {nmg}: X2c={X2:.2f} gl={G-1} p={p:.3f} z={((Og-Eg)/np.sqrt(Eg*fac)).round(2).tolist()}")
    # volante rows (decadas 1-10,...) as layout
    rows = np.array([(d-1)//10 for d in range(1,61)])
    Og = np.array([O[rows==k].sum() for k in range(6)]); Eg = np.full(6, m*6*10/60)
    X2 = ((Og-Eg)**2/Eg).sum()/fac; p = stats.chi2.sf(X2, 5)
    res['linha_volante'] = {'obs': Og.tolist(), 'X2c': X2, 'gl': 5, 'p': p}
    print(f"{label} linha_volante: X2c={X2:.2f} p={p:.3f}")
    # per-number chi2 within era
    E = m*0.1; X2n = ((O-E)**2/E).sum()/fac; pn = stats.chi2.sf(X2n, 59)
    z = (O-E)/np.sqrt(m*0.1*0.9)
    res['por_dezena'] = {'X2c': X2n, 'gl': 59, 'p': pn, 'top': [(int(i+1), round(float(z[i]),2)) for i in np.argsort(-z)[:5]], 'bottom': [(int(i+1), round(float(z[i]),2)) for i in np.argsort(z)[:5]]}
    print(f"{label} por dezena: X2c={X2n:.1f} p={pn:.4f} top={res['por_dezena']['top']} bottom={res['por_dezena']['bottom']}")
    return res
R['digitos'] = {'era1_C1_C1139': digit_tests(era1, 'ERA1'), 'era2_C1140_': digit_tests(era2, 'ERA2'), 'total': digit_tests(np.ones(n,bool), 'TOTAL')}
# era-level persistence: corr of per-number freq era1 vs era2; within era2 halves
O1 = X[era1].sum(0); O2 = X[era2].sum(0)
idx2 = np.where(era2)[0]; h = len(idx2)//2
O2a = X[idx2[:h]].sum(0); O2b = X[idx2[h:]].sum(0)
idx1 = np.where(era1)[0]; h1 = len(idx1)//2
O1a = X[idx1[:h1]].sum(0); O1b = X[idx1[h1:]].sum(0)
R['persistencia'] = {'spearman_era1_era2': stats.spearmanr(O1,O2)[0], 'p_era1_era2': stats.spearmanr(O1,O2)[1],
                     'spearman_era2_metades': stats.spearmanr(O2a,O2b)[0], 'p_era2_metades': stats.spearmanr(O2a,O2b)[1],
                     'spearman_era1_metades': stats.spearmanr(O1a,O1b)[0], 'p_era1_metades': stats.spearmanr(O1a,O1b)[1]}
print("persistencia:", {k: round(v,3) for k,v in R['persistencia'].items()})
for d in [10,26,53,21,55,15]:
    print(f"dezena {d}: era1={O1[d-1]} (esp {era1.sum()*0.1:.1f}) era2={O2[d-1]} (esp {era2.sum()*0.1:.1f})")
json.dump(R, open(OUT,'w'), default=float, indent=0)
