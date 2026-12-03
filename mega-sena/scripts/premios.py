import sys, os, json, re, numpy as np, pandas as pd
from math import comb
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from space import features
df = pd.read_pickle(sys.argv[1]); OUT = sys.argv[2]
p4 = comb(6,4)*comb(54,2)/comb(60,6); p5 = 6*54/comb(60,6); p6 = 1/comb(60,6)
R = {}
n = len(df); conc = df.concurso.values
D = df[[f'd{i}' for i in range(1,7)]].values.astype(int)
# ---------- A. ganhadores / acumulacao ----------
w6 = df.w6.values
R['sena'] = {'concursos_com_ganhador': int((w6>0).sum()), 'pct': float((w6>0).mean()*100), 'total_ganhadores': int(w6.sum()),
             'dist_w6': {str(k): int((w6==k).sum()) for k in range(0,6)} | {'6+': int((w6>=6).sum())}, 'max_w6': int(w6.max()), 'max_w6_conc': int(conc[np.argmax(w6)])}
runs=[]; cur=0; start=None
for i,w in enumerate(w6):
    if w==0:
        if cur==0: start=i
        cur+=1
    else:
        if cur>0: runs.append((cur, int(conc[start]), int(conc[i-1])))
        cur=0
if cur>0: runs.append((cur, int(conc[start]), int(conc[n-1])))
runs.sort(key=lambda x:-x[0])
R['acumulacao'] = {'maiores_sequencias': runs[:8], 'n_sequencias': len(runs), 'media_seq': float(np.mean([r[0] for r in runs])), 'sequencia_atual': int(cur), 'seq_atual_desde': int(conc[start]) if cur>0 else None}
print("sena:", R['sena']); print("acumulacao:", R['acumulacao'])
# by era/year share of draws with winner
df['ano']=df.data.dt.year
R['pct_com_ganhador_ano'] = df.groupby('ano').apply(lambda g: round(float((g.w6>0).mean()*100),1), include_groups=False).to_dict()
# ---------- B. premios nominais ----------
won = df[df.w6>0]
top = won.sort_values('r6', ascending=False).head(10)
R['maiores_rateios_sena'] = [{'concurso': int(r.concurso), 'data': str(r.data.date()), 'ganhadores': int(r.w6), 'rateio': float(r.r6)} for r in top.itertuples()]
R['rateio_mediano_ano'] = df.groupby('ano').agg(r6_med=('r6', lambda s: float(s[s>0].median()) if (s>0).any() else None), r5_med=('r5','median'), r4_med=('r4','median'), w4_med=('w4','median'), w5_med=('w5','median')).round(2).to_dict(orient='index')
print("maiores rateios:", R['maiores_rateios_sena'][:5])
# ---------- C/D. arrecadacao e payout ----------
A = df[df.arrec>0].copy()
A = A[A.concurso>=1077]
A['premios'] = A.w6*A.r6 + A.w5*A.r5 + A.w4*A.r4
tot_a = A.arrec.sum(); tot_p = A.premios.sum()
R['arrecadacao'] = {'periodo': f"C{int(A.concurso.min())}-C{int(A.concurso.max())}", 'n': int(len(A)), 'total': float(tot_a), 'premios_pagos': float(tot_p), 'payout_pct': float(tot_p/tot_a*100),
                    'por_ano': A.groupby('ano').arrec.sum().round(0).to_dict()}
print(f"arrecadacao {R['arrecadacao']['periodo']}: total R$ {tot_a:,.0f} premios R$ {tot_p:,.0f} payout {tot_p/tot_a*100:.1f}%")
# ---------- E. preco implicito ----------
A['ratio4'] = A.w4/A.arrec
R['preco_implicito_ano'] = {int(k): float(p4/v) for k,v in A.groupby('ano').ratio4.mean().items()}
for a,b,lab in [(2850,2886,'antes C2887 (R$5,00 oficial)'),(2887,3093,'desde C2887 (R$6,00 oficial)')]:
    s = A[(A.concurso>=a)&(A.concurso<=b)]
    R.setdefault('preco_check',{})[lab] = float(p4/s.ratio4.mean())
print("preco check:", R['preco_check'])
# ---------- F. popularidade ----------
A = A.sort_values('concurso').reset_index(drop=True)
A['ref'] = A.ratio4.rolling(101, center=True, min_periods=30).mean()
A['pop4'] = A.ratio4/A.ref
A['ratio5'] = A.w5/A.arrec; A['ref5'] = A.ratio5.rolling(101, center=True, min_periods=30).mean(); A['pop5'] = A.ratio5/A.ref5
A['N'] = A.arrec * A.ref / p4     # combinacoes apostadas estimadas (= arrec/preco_implicito local)
A['lam6'] = A.N*p6
y = np.log(A.pop4.values)
Dd = A[[f'd{i}' for i in range(1,7)]].values.astype(int)
Xd = np.zeros((len(A),60)); Xd[np.arange(len(A))[:,None], Dd-1]=1
F = features(Dd.astype(np.uint8))
def ols(Xm, yv):
    b, *_ = np.linalg.lstsq(Xm, yv, rcond=None); return b
b = ols(Xd, y); beta = b - b.mean()
res = y - Xd@b; r2 = 1 - res.var()/y.var()
# out of sample: even/odd concurso
ev = (A.concurso.values%2==0)
b_ev = ols(Xd[ev], y[ev]); pred = Xd[~ev]@b_ev; r2_oos = 1 - ((y[~ev]-pred)**2).mean()/((y[~ev]-y[~ev].mean())**2).mean()
b_od = ols(Xd[~ev], y[~ev]); rho_beta = stats.spearmanr(b_ev - b_ev.mean(), b_od - b_od.mean())[0]
h = len(A)//2
b_h1 = ols(Xd[:h], y[:h]); pred2 = Xd[h:]@b_h1; r2_oos_t = 1 - ((y[h:]-pred2)**2).mean()/((y[h:]-y[h:].mean())**2).mean()
b_h2 = ols(Xd[h:], y[h:]); rho_beta_t = stats.spearmanr(b_h1-b_h1.mean(), b_h2-b_h2.mean())[0]
R['popularidade'] = {'n_concursos': int(len(A)), 'dp_log_pop4': float(y.std()), 'R2_in': float(r2), 'R2_oos_par_impar': float(r2_oos), 'R2_oos_temporal': float(r2_oos_t),
                     'spearman_betas_par_impar': float(rho_beta), 'spearman_betas_metades': float(rho_beta_t),
                     'beta': {int(i+1): float(beta[i]) for i in range(60)}, 'mult': {int(i+1): float(np.exp(beta[i])) for i in range(60)}}
o = np.argsort(-beta)
print(f"pop: n={len(A)} sd(log pop4)={y.std():.3f} R2 in={r2:.3f} oos(par/impar)={r2_oos:.3f} oos(temporal)={r2_oos_t:.3f} rho betas par/impar={rho_beta:.3f} metades={rho_beta_t:.3f}")
print("mais populares:", [(int(i+1), round(float(np.exp(beta[i])),3)) for i in o[:15]])
print("menos populares:", [(int(i+1), round(float(np.exp(beta[i])),3)) for i in o[-15:]])
# group summaries
grp = {'1-12 (meses)': range(1,13), '13-31 (dias)': range(13,32), '32-60': range(32,61)}
R['popularidade']['grupos'] = {k: float(np.mean([np.exp(beta[i-1]) for i in v])) for k,v in grp.items()}
print("grupos:", R['popularidade']['grupos'])
# pattern model
pat = np.column_stack([F['consec'], F['linha_max'], F['final_max'], (F['ate31']==6).astype(float)])
Xp = np.column_stack([Xd, pat]); bp = ols(Xp, y)
res2 = y - Xp@bp
# SEs for pattern coefs
sig2 = res2.var()*len(y)/(len(y)-Xp.shape[1]); cov = sig2*np.linalg.pinv(Xp.T@Xp); se = np.sqrt(np.diag(cov))[-4:]
names = ['pares_consecutivos','max_mesma_linha','max_mesmo_final','todas_ate_31']
R['popularidade']['padroes'] = {nm: {'coef_log': float(c), 'mult': float(np.exp(c)), 'z': float(c/s)} for nm,c,s in zip(names, bp[-4:], se)}
b2 = bp[:60]; R['popularidade']['beta_modelo2'] = {int(i+1): float(b2[i]-b2.mean()) for i in range(60)}
R['popularidade']['R2_modelo2_in'] = float(1-res2.var()/y.var())
ev2 = ev; bpe = ols(Xp[ev2], y[ev2]); pr2 = Xp[~ev2]@bpe; R['popularidade']['R2_modelo2_oos_par_impar'] = float(1-((y[~ev2]-pr2)**2).mean()/((y[~ev2]-y[~ev2].mean())**2).mean())
print("padroes:", {k:(round(v['mult'],3), round(v['z'],1)) for k,v in R['popularidade']['padroes'].items()})
# relation with jackpot winners: expected W6 under uniform vs popularity
A['pop_pred'] = np.exp(Xd@b - (Xd@b).mean())
A['exp6_unif'] = A.lam6
# decile analysis
A['dec'] = pd.qcut(A.pop4, 5, labels=False)
tab = A.groupby('dec').agg(pop4_med=('pop4','median'), w6_tot=('w6','sum'), exp6=('exp6_unif','sum'), w5_ratio=('pop5','median'), n=('concurso','size'))
tab['w6_sobre_esperado'] = tab.w6_tot/tab.exp6
R['popularidade']['quintis'] = tab.round(3).reset_index().to_dict(orient='records')
print(tab.round(3).to_string())
# Poisson fit W6 ~ lam6 * pop4^gamma
from scipy.optimize import minimize_scalar
lp = np.log(A.pop4.values); lam = A.lam6.values; k = A.w6.values
def nll(g):
    mu = lam*np.exp(g*lp); return (mu - k*np.log(mu)).sum()
opt = minimize_scalar(nll, bounds=(0,5), method='bounded')
g = opt.x
mu0 = lam; mu1 = lam*np.exp(g*lp)
R['popularidade']['gamma_sena'] = float(g)
R['popularidade']['ganhadores_obs_total'] = int(k.sum()); R['popularidade']['esperado_uniforme_total'] = float(mu0.sum()); R['popularidade']['esperado_com_pop_total'] = float(mu1.sum())
R['popularidade']['P_acumular_obs'] = float((k==0).mean()); R['popularidade']['P_acumular_pred_unif'] = float(np.exp(-mu0).mean()); R['popularidade']['P_acumular_pred_pop'] = float(np.exp(-mu1).mean())
print(f"gamma={g:.2f}; W6 obs={k.sum()} esp uniforme={mu0.sum():.1f} esp com pop={mu1.sum():.1f}; P(acumular) obs={np.mean(k==0):.3f} unif={np.exp(-mu0).mean():.3f} pop={np.exp(-mu1).mean():.3f}")
# virada table
vir = df[((df.data.dt.month==12)&(df.data.dt.day==31))|((df.data.dt.month==1)&(df.data.dt.day==1))]
vir = vir[vir.concurso>=1140]
Av = A.set_index('concurso')
R['virada'] = []
for r in vir.itertuples():
    pp = Av.pop4.get(r.concurso, np.nan); NN = Av.N.get(r.concurso, np.nan)
    R['virada'].append({'concurso': int(r.concurso), 'data': str(r.data.date()), 'dezenas': [int(getattr(r,f'd{i}')) for i in range(1,7)], 'ganhadores': int(r.w6), 'rateio': float(r.r6),
                        'arrecadacao': float(r.arrec), 'apostas_estimadas': float(NN), 'esperado_unif': float(NN*p6), 'pop4': float(pp)})
for v in R['virada']: print(v['concurso'], v['dezenas'], 'ganh', v['ganhadores'], 'esp_unif %.1f'%v['esperado_unif'], 'pop4 %.2f'%v['pop4'])
# extremes of popularity among draws
ext = A.sort_values('pop4')
R['popularidade']['sorteios_mais_populares'] = [{'concurso': int(r.concurso), 'dezenas': [int(getattr(r,f'd{i}')) for i in range(1,7)], 'pop4': float(r.pop4), 'w6': int(r.w6)} for r in ext.tail(8).iloc[::-1].itertuples()]
R['popularidade']['sorteios_menos_populares'] = [{'concurso': int(r.concurso), 'dezenas': [int(getattr(r,f'd{i}')) for i in range(1,7)], 'pop4': float(r.pop4), 'w6': int(r.w6)} for r in ext.head(8).itertuples()]
print("mais populares:", R['popularidade']['sorteios_mais_populares'][:5])
print("menos populares:", R['popularidade']['sorteios_menos_populares'][:5])
# ---------- G. UF ----------
ufs = {}
canal_by_year = {}
for r in df[df.w6>0].itertuples():
    s = r.cidade if isinstance(r.cidade, str) else ''
    if not s: continue
    for part in [x.strip() for x in s.split(';') if x.strip()]:
        up = part.upper()
        if 'CANAL' in up and 'ELETR' in up:
            uf = 'CANAL ELETRÔNICO'; canal_by_year[r.ano] = canal_by_year.get(r.ano,0)+1
        else:
            m = re.search(r'/([A-Za-z]{2})\s*$', part)
            uf = m.group(1).upper() if m else (up if re.fullmatch(r'[A-Z]{2}', up) else 'OUTRO:'+part)
        ufs[uf] = ufs.get(uf,0)+1
R['ufs_entradas'] = dict(sorted(ufs.items(), key=lambda kv:-kv[1]))
R['canal_eletronico_por_ano'] = canal_by_year
print("UFs:", list(R['ufs_entradas'].items())[:15]); print("canal eletronico:", canal_by_year)
json.dump(R, open(OUT,'w'), default=float, indent=0)
A[['concurso','arrec','w4','w5','w6','pop4','pop5','N','lam6']].to_csv(os.path.join(os.path.dirname(OUT),'popularidade_por_concurso.csv'), index=False)
