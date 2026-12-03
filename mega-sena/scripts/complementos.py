import sys, os, json, numpy as np, pandas as pd
from math import comb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from space import combos
RP = json.load(open(sys.argv[1])); RR = json.load(open(sys.argv[2])); OUT = sys.argv[3]; df = pd.read_pickle(sys.argv[4])
beta = np.array([RP['popularidade']['beta_modelo2'][str(i)] for i in range(1,61)])
beta1 = np.array([RP['popularidade']['beta'][str(i)] for i in range(1,61)])
pat = RP['popularidade']['padroes']
g = RP['popularidade']['gamma_sena']
C = combos()
R = {}
# popularidade (log pop4) de todas as combinacoes: soma dos betas + padroes (sem mult5, colinear)
B = 5_000_000; vals = []
lut = np.concatenate([[0], beta]).astype(np.float32)
for i in range(0, len(C), B):
    c = np.asarray(C[i:i+B]); s = lut[c].sum(1)
    d = np.diff(c.astype(np.int16), axis=1); consec = (d==1).sum(1)
    dec = (c.astype(np.int16)-1)//10; lm = np.stack([(dec==k).sum(1) for k in range(6)],1).max(1)
    fin = c%10; fm = np.stack([(fin==k).sum(1) for k in range(10)],1).max(1)
    a31 = (c<=31).all(1)
    s = s + pat['pares_consecutivos']['coef_log']*consec + pat['max_mesma_linha']['coef_log']*lm + pat['max_mesmo_final']['coef_log']*fm + pat['todas_ate_31']['coef_log']*a31
    vals.append(s.astype(np.float32))
V = np.concatenate(vals); mu = float(V.mean()); V = V - mu
qs = [0.01,0.05,0.10,0.25,0.5,0.75,0.9,0.95,0.99]
R['pop4_percentis'] = {str(q): float(np.exp(np.quantile(V, q))) for q in qs}
R['pop6_percentis'] = {str(q): float(np.exp(g*np.quantile(V, q))) for q in qs}
print("pop4 percentis (multiplicador):", {k: round(v,3) for k,v in R['pop4_percentis'].items()})
print("pop6 percentis:", {k: round(v,3) for k,v in R['pop6_percentis'].items()})
imin = int(np.argmin(V)); imax = int(np.argmax(V))
R['comb_menos_popular'] = {'dezenas': np.asarray(C[imin]).tolist(), 'pop4': float(np.exp(V[imin]))}
R['comb_mais_popular'] = {'dezenas': np.asarray(C[imax]).tolist(), 'pop4': float(np.exp(V[imax]))}
print("menos popular:", R['comb_menos_popular'], "mais popular:", R['comb_mais_popular'])
def pop_of(game):
    c = np.array(sorted(game)); s = beta[c-1].sum()
    d = np.diff(c); consec=(d==1).sum(); dec=(c-1)//10; lm=np.bincount(dec,minlength=6).max(); fm=np.bincount(c%10,minlength=10).max(); a31=int((c<=31).all())
    s += pat['pares_consecutivos']['coef_log']*consec + pat['max_mesma_linha']['coef_log']*lm + pat['max_mesmo_final']['coef_log']*fm + pat['todas_ate_31']['coef_log']*a31
    s -= mu
    return float(np.exp(s)), float((V < s).mean())
ex = {'1-2-3-4-5-6': [1,2,3,4,5,6], 'Virada 2018 (5-10-12-18-25-33)': [5,10,12,18,25,33], 'Virada 2009 (10-27-40-46-49-58)': [10,27,40,46,49,58],
      'top6 freq era2 (10-11-53-27-35-46)': [10,11,53,27,35,46], 'C3093 (9-11-20-32-40-49)': [9,11,20,32,40,49]}
R['exemplos_pop'] = {}
for k,gm in ex.items():
    p, pct = pop_of(gm); R['exemplos_pop'][k] = {'pop4': p, 'pop6': p**g, 'percentil': pct}
    print(f"{k}: pop4={p:.3f} pop6~{p**g:.3f} percentil={pct*100:.1f}%")
del V
# tabela de apostas por tamanho (preco R$6,00 base desde C2887)
tab = []
for k in range(6,21):
    ps = comb(k,6)/comb(60,6); pq = comb(k,5)*comb(60-k,1)/comb(60,6); pd4 = comb(k,4)*comb(60-k,2)/comb(60,6)
    tab.append({'k': k, 'combinacoes': comb(k,6), 'preco': 6.0*comb(k,6), 'P_sena_1_em': 1/ps, 'P_quina_1_em': 1/pq if pq>0 else None, 'P_quadra_1_em': 1/pd4 if pd4>0 else None})
R['tabela_apostas'] = tab
for t in tab: print(t)
# distribuicao de acertos de 1 jogo de 6
R['dist_acertos_jogo6'] = {j: comb(6,j)*comb(54,6-j)/comb(60,6) for j in range(7)}
print("acertos jogo 6:", {j: f"{v:.6g}" for j,v in R['dist_acertos_jogo6'].items()})
# cruzamento frequencia era2 (encolhida) x popularidade
eb = {r['dezena']: r for r in RR['eb']['tabela']}
rows = []
for d in range(1,61):
    pf = eb[d]['p_encolhida']; pm = float(np.exp(beta1[d-1]))
    rows.append({'dezena': d, 'p_encolhida_era2': pf, 'pop_mult': pm, 'indice_valor': (pf/0.1)/pm})
rows.sort(key=lambda r: -r['indice_valor'])
R['frequencia_x_popularidade'] = rows
print("melhor indice valor:", [(r['dezena'], round(r['p_encolhida_era2']*100,2), round(r['pop_mult'],3), round(r['indice_valor'],3)) for r in rows[:12]])
print("pior indice valor:", [(r['dezena'], round(r['p_encolhida_era2']*100,2), round(r['pop_mult'],3), round(r['indice_valor'],3)) for r in rows[-8:]])
# payout por ano
A = df[(df.arrec>0)&(df.concurso>=1077)].copy(); A['ano']=A.data.dt.year
A['premios'] = A.w6*A.r6 + A.w5*A.r5 + A.w4*A.r4
pa = A.groupby('ano').agg(arrec=('arrec','sum'), premios=('premios','sum'))
pa['payout_pct'] = pa.premios/pa.arrec*100
R['payout_ano'] = pa.round(2).reset_index().to_dict(orient='records')
print(pa.round(1).to_string())
# faixas de premio medias recentes (ultimos 100 concursos)
last = df.tail(100)
R['premios_recentes'] = {'r4_mediana': float(last.r4.median()), 'r5_mediana': float(last.r5.median()), 'w4_mediana': float(last.w4.median()), 'w5_mediana': float(last.w5.median()),
                         'arrec_mediana': float(last.arrec.median()), 'acumulado_atual': float(df.acum6.iloc[-1]), 'estimativa_prox': float(df.estim.iloc[-1]), 'acum_virada_atual': float(df.acum_virada.iloc[-1])}
print(R['premios_recentes'])
json.dump(R, open(OUT,'w'), default=float, indent=0)
