import sys, os, json, numpy as np, pandas as pd
from math import comb
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
df = pd.read_pickle(sys.argv[1]); OUT = sys.argv[2]
D = df[[f'd{i}' for i in range(1,7)]].values.astype(int)
n = len(D); conc = df.concurso.values; N=60; K=6; p=K/N
X = np.zeros((n,61), dtype=np.int8)
for j in range(6): X[np.arange(n), D[:,j]] = 1
X = X[:,1:]  # (n,60), col i -> dezena i+1
R = {}
# ---------- frequencia total ----------
O = X.sum(0); E = n*p; sd = np.sqrt(n*p*(1-p))
z = (O-E)/sd
X2 = ((O-E)**2/E).sum(); fac = (1-p)*N/(N-1); X2c = X2/fac
pval = stats.chi2.sf(X2c, N-1)
R['freq'] = {'n_concursos': int(n), 'esperado_por_dezena': E, 'dp': sd, 'obs': O.tolist(), 'z': z.round(3).tolist(),
  'X2_bruto': X2, 'fator_correcao': fac, 'X2_corrigido': X2c, 'gl': N-1, 'p_valor': pval,
  'max_z': float(z.max()), 'min_z': float(z.min()), 'dez_max': int(np.argmax(O)+1), 'dez_min': int(np.argmin(O)+1)}
print(f"Freq: E={E:.1f} sd={sd:.2f} X2={X2:.2f} X2c={X2c:.2f} p={pval:.4f} maxz={z.max():.2f}({np.argmax(O)+1}) minz={z.min():.2f}({np.argmin(O)+1})")
order = np.argsort(-O)
print("Top10:", [(int(i+1), int(O[i]), round(float(z[i]),2)) for i in order[:10]])
print("Bottom10:", [(int(i+1), int(O[i]), round(float(z[i]),2)) for i in order[-10:]])
# Bonferroni
zc = stats.norm.isf(0.025/60)
R['freq']['z_bonferroni_5pct'] = zc
R['freq']['n_dezenas_alem_bonf'] = int((np.abs(z)>zc).sum())
R['freq']['n_dezenas_abs_z_gt_2'] = int((np.abs(z)>2).sum())
print("bonf z:", round(zc,3), "n beyond:", int((np.abs(z)>zc).sum()), " n |z|>2:", int((np.abs(z)>2).sum()), "(esperado ~", round(60*2*stats.norm.sf(2),1),")")
# ---------- janelas ----------
wins = [10,25,50,100,200,300,500,1000]
R['janelas'] = {}
for w in wins:
    Ow = X[-w:].sum(0)
    R['janelas'][w] = Ow.tolist()
# ---------- blocos (eras) ----------
nb = 6
edges = np.linspace(0, n, nb+1).astype(int)
blocks = []
M = []
for b in range(nb):
    a, e = edges[b], edges[b+1]
    Ob = X[a:e].sum(0); nbk = e-a; Eb = nbk*p
    X2b = ((Ob-Eb)**2/Eb).sum()/fac
    pb = stats.chi2.sf(X2b, N-1)
    blocks.append({'de': int(conc[a]), 'ate': int(conc[e-1]), 'data_de': str(df.data.iloc[a].date()), 'data_ate': str(df.data.iloc[e-1].date()),
                   'n': int(nbk), 'X2c': X2b, 'p': pb, 'top5': [int(i+1) for i in np.argsort(-Ob)[:5]], 'bottom5': [int(i+1) for i in np.argsort(Ob)[:5]]})
    M.append(Ob)
M = np.array(M)
# homogeneity (contingency) with correction
rows = M.sum(1, keepdims=True); cols = M.sum(0, keepdims=True); Ex = rows*cols/M.sum()
X2h = ((M-Ex)**2/Ex).sum()/fac; dfh = (nb-1)*(N-1); ph = stats.chi2.sf(X2h, dfh)
R['blocos'] = {'blocos': blocks, 'homog_X2c': X2h, 'gl': dfh, 'p': ph}
for b in blocks: print("bloco", b['de'], b['ate'], b['data_de'], b['data_ate'], "X2c=%.1f p=%.3f"%(b['X2c'], b['p']), b['top5'])
print("homogeneidade entre blocos X2c=%.1f gl=%d p=%.3f"%(X2h, dfh, ph))
# rank correlation of frequencies first half vs second half
h = n//2
O1 = X[:h].sum(0); O2 = X[h:].sum(0)
rho, prho = stats.spearmanr(O1, O2)
R['metades'] = {'spearman': rho, 'p': prho}
print("Spearman freq 1a metade x 2a metade: rho=%.3f p=%.3f"%(rho, prho))
# ---------- atrasos ----------
last = np.full(60, -1); gaps = [[] for _ in range(60)]
first = np.full(60, -1)
for t in range(n):
    for d in D[t]:
        i = d-1
        if last[i] >= 0: gaps[i].append(t-last[i])
        else: first[i] = t
        last[i] = t
atraso_atual = (n-1) - last
atraso_max = []; atraso_max_onde = []
for i in range(60):
    g = gaps[i]
    runs = [x-1 for x in g] + [first[i], atraso_atual[i]]  # misses between appearances, initial, current
    mx = max(runs); atraso_max.append(int(mx))
    # where: find the gap end concurso
    if mx == atraso_atual[i]: atraso_max_onde.append('em curso')
    elif mx == first[i] and mx not in [x-1 for x in g]: atraso_max_onde.append('inicio')
    else:
        # locate
        idxs = [k for k,x in enumerate(g) if x-1==mx][0]
        # appearance indices
        app = np.where(X[:,i]==1)[0]
        atraso_max_onde.append(f"C{int(conc[app[idxs]])+0}->C{int(conc[app[idxs+1]])}")
mean_gap = [float(np.mean(g)) for g in gaps]
R['atrasos'] = {'atraso_atual': atraso_atual.tolist(), 'atraso_max': atraso_max, 'atraso_max_onde': atraso_max_onde,
                'gap_medio': mean_gap, 'ultima_aparicao': [int(conc[l]) for l in last]}
allg = np.concatenate([np.array(g) for g in gaps])
# gap distribution vs geometric
gmax = 40
obs_g = np.array([np.sum(allg==k) for k in range(1,gmax)] + [np.sum(allg>=gmax)])
pg = np.array([(1-p)**(k-1)*p for k in range(1,gmax)] + [(1-p)**(gmax-1)])
exp_g = pg*len(allg)
X2g = ((obs_g-exp_g)**2/exp_g).sum(); pgv = stats.chi2.sf(X2g, len(obs_g)-1)
R['gaps'] = {'n_gaps': int(len(allg)), 'media': float(allg.mean()), 'teorico_media': 1/p, 'X2': X2g, 'gl': len(obs_g)-1, 'p_aprox': pgv,
             'obs': obs_g.tolist(), 'esp': exp_g.round(2).tolist(), 'max_gap_global': int(allg.max())}
print("gaps: n=%d media=%.3f (teor 10) X2=%.1f gl=%d p~%.3f maxgap=%d"%(len(allg), allg.mean(), X2g, len(obs_g)-1, pgv, allg.max()))
o2 = np.argsort(-atraso_atual)
print("Atraso atual top:", [(int(i+1), int(atraso_atual[i])) for i in o2[:12]])
o3 = np.argsort(-np.array(atraso_max))
print("Atraso max top:", [(int(i+1), atraso_max[i], atraso_max_onde[i]) for i in o3[:10]])
# ---------- ciclos ----------
cycles = []; seen=set(); start=0
for t in range(n):
    seen |= set(D[t].tolist())
    if len(seen)==60:
        cycles.append({'inicio': int(conc[start]), 'fim': int(conc[t]), 'len': int(t-start+1)}); seen=set(); start=t+1
open_cycle = {'inicio': int(conc[start]) if start<n else None, 'concursos_ate_agora': int(n-start), 'faltam': sorted(set(range(1,61))-seen), 'n_faltam': 60-len(seen)}
# theory via Markov chain
P = np.zeros((61,61))
for m in range(61):
    for x in range(0, min(m,6)+1):
        P[m, m-x] = comb(m,x)*comb(60-m,6-x)/comb(60,6)
state = np.zeros(61); state[60]=1; cdf=[]
for t in range(1,301):
    state = state@P; cdf.append(state[0])
cdf = np.array(cdf); pmf = np.diff(np.concatenate([[0],cdf]))
Lt = np.arange(1,301); mean_t = (Lt*pmf).sum(); 
med_t = int(Lt[np.searchsorted(cdf,0.5)])
L = np.array([c['len'] for c in cycles])
# KS-like: compare via chi-square bins by theoretical quantiles
qs = [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9]
cuts = [int(Lt[np.searchsorted(cdf,q)]) for q in qs]
R['ciclos'] = {'n_ciclos': len(cycles), 'media_obs': float(L.mean()), 'mediana_obs': float(np.median(L)), 'min': int(L.min()), 'max': int(L.max()),
  'media_teor': float(mean_t), 'mediana_teor': med_t, 'p10_teor': cuts[0], 'p90_teor': cuts[-1],
  'ciclo_aberto': open_cycle, 'ultimos': cycles[-8:], 'pmf_teor_1a120': pmf[:120].round(6).tolist()}
# chi-square on decile bins
bins = [0]+cuts+[10**9]
ob = np.histogram(L, bins=np.array(bins)+0.5)[0]
pb = np.diff(np.concatenate([[0], [cdf[c-1] for c in cuts], [1]]))
eb = pb*len(L); X2cy = ((ob-eb)**2/eb).sum(); pcy = stats.chi2.sf(X2cy, len(ob)-1)
R['ciclos'].update({'X2': X2cy, 'gl': len(ob)-1, 'p': pcy})
print("ciclos: n=%d media=%.2f (teor %.2f) mediana=%.1f (teor %d) min=%d max=%d X2=%.1f p=%.3f"%(len(L), L.mean(), mean_t, np.median(L), med_t, L.min(), L.max(), X2cy, pcy))
print("ciclo aberto:", open_cycle)
print("P(ciclo<=k) teor:", {k: round(float(cdf[k-1]),3) for k in [20,30,40,50,60,70,80,100]})
# ---------- pares e trios ----------
Pm = X.T.astype(np.int32) @ X.astype(np.int32)
iu = np.triu_indices(60,1)
pc = Pm[iu]; Ep = n*comb(58,4)/comb(60,6)
op = np.argsort(-pc)
toppairs = [(int(iu[0][k]+1), int(iu[1][k]+1), int(pc[k])) for k in op[:15]]
botpairs = [(int(iu[0][k]+1), int(iu[1][k]+1), int(pc[k])) for k in op[-10:]]
from itertools import combinations
tri = {}
for row in D:
    for t3 in combinations(row.tolist(),3):
        tri[t3] = tri.get(t3,0)+1
Et = n*comb(57,3)/comb(60,6)
tvals = np.array(list(tri.values()))
toptri = sorted(tri.items(), key=lambda kv:-kv[1])[:12]
n_tri_never = comb(60,3)-len(tri)
R['pares'] = {'esperado': Ep, 'max': int(pc.max()), 'min': int(pc.min()), 'top': toppairs, 'bottom': botpairs, 'dp_obs': float(pc.std()), 'dp_teor_aprox': float(np.sqrt(Ep*(1-Ep/n)))}
R['trios'] = {'esperado': Et, 'max': int(tvals.max()), 'top': [(list(k),v) for k,v in toptri], 'n_trios_nunca': int(n_tri_never), 'n_trios_total': comb(60,3),
  'esperado_nunca': comb(60,3)*(1-comb(57,3)/comb(60,6))**n}
print("pares: E=%.2f max=%d min=%d top=%s"%(Ep, pc.max(), pc.min(), toppairs[:8]))
print("pares bottom:", botpairs)
print("trios: E=%.3f max=%d nunca=%d (esperado nunca %.0f) top=%s"%(Et, tvals.max(), n_tri_never, R['trios']['esperado_nunca'], toptri[:6]))
# ---------- sobreposicao entre concursos ----------
Ov = X.astype(np.int16) @ X.T.astype(np.int16)
iu2 = np.triu_indices(n,1)
ovv = Ov[iu2]
cnt_ov = {k: int((ovv==k).sum()) for k in range(7)}
npairs = len(ovv)
p_ov = {k: comb(6,k)*comb(54,6-k)/comb(60,6) for k in range(7)}
exp_ov = {k: npairs*p_ov[k] for k in range(7)}
five = [(int(conc[a]), int(conc[b])) for a,b in zip(*np.where(np.triu(Ov,1)==5))]
R['sobreposicao'] = {'n_pares_concursos': int(npairs), 'obs': cnt_ov, 'esp': exp_ov, 'pares_com_5': five}
print("overlap obs:", cnt_ov); print("overlap esp:", {k: round(v,2) for k,v in exp_ov.items()}); print("pares com 5 iguais:", five)
# ---------- repeticao do anterior (lags) ----------
rep = {}
for lag in [1,2,3,4,5,10]:
    r = np.array([len(set(D[t])&set(D[t-lag])) for t in range(lag,n)])
    ob = np.array([(r==k).sum() for k in range(4)] + [(r>=4).sum()])
    pe = np.array([p_ov[k] for k in range(4)] + [sum(p_ov[k] for k in range(4,7))])
    eb = pe*len(r); X2r = ((ob-eb)**2/eb)[:4].sum() + ((ob[4]-eb[4])**2/eb[4] if eb[4]>0 else 0)
    # merge 3 and >=4 for chi2 validity
    ob2 = np.array([ob[0],ob[1],ob[2],ob[3]+ob[4]]); eb2 = np.array([eb[0],eb[1],eb[2],eb[3]+eb[4]])
    X2r = ((ob2-eb2)**2/eb2).sum(); pr = stats.chi2.sf(X2r, 3)
    rep[lag] = {'media_obs': float(r.mean()), 'media_teor': 0.6, 'obs': ob.tolist(), 'esp': eb.round(2).tolist(), 'X2': X2r, 'p': pr}
    print(f"lag {lag}: media={r.mean():.4f} obs={ob.tolist()} esp={eb.round(1).tolist()} X2={X2r:.2f} p={pr:.3f}")
R['repeticao'] = rep
# ---------- Markov por dezena ----------
a11 = int((X[1:]*X[:-1]).sum()); a10 = int(((1-X[1:])*X[:-1]).sum())
a01 = int((X[1:]*(1-X[:-1])).sum()); a00 = int(((1-X[1:])*(1-X[:-1])).sum())
p_after_hit = a11/(a11+a10); p_after_miss = a01/(a01+a00)
R['markov'] = {'P_sai_dado_saiu': p_after_hit, 'P_sai_dado_nao_saiu': p_after_miss, 'n_saiu': a11+a10, 'n_nao_saiu': a01+a00}
print(f"Markov: P(sai|saiu antes)={p_after_hit:.4f} P(sai|nao saiu)={p_after_miss:.4f}")
json.dump(R, open(OUT,'w'), default=float, indent=0)
print("saved")
