import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from space import combos, features, N_ALL
df = pd.read_pickle(sys.argv[1]); OUT=sys.argv[2]
D = df[[f'd{i}' for i in range(1,7)]].values.astype(np.uint8)
FO = features(D)
def masks(F):
    return {
     'F1 soma 141-220': (F['soma']>=141)&(F['soma']<=220),
     'F2 pares 2-4': (F['par']>=2)&(F['par']<=4),
     'F3 baixas(1-30) 2-4': (F['baixa']>=2)&(F['baixa']<=4),
     'F4 consecutivos <=1': F['consec']<=1,
     'F5 linhas distintas >=4': F['linhas_distintas']>=4,
     'F6 primos 1-3': (F['primo']>=1)&(F['primo']<=3),
    }
C = combos(); B=5_000_000
names = list(masks(FO).keys())
cnt_single = {k:0 for k in names}; cnt_all = 0; cnt_15 = 0
for i in range(0, len(C), B):
    F = features(np.asarray(C[i:i+B])); M = masks(F)
    for k in names: cnt_single[k] += int(M[k].sum())
    allm = np.ones(len(F['soma']), bool)
    for k in names: allm &= M[k]
    cnt_all += int(allm.sum())
    m15 = M['F1 soma 141-220']&M['F2 pares 2-4']&M['F3 baixas(1-30) 2-4']&M['F4 consecutivos <=1']&M['F5 linhas distintas >=4']
    cnt_15 += int(m15.sum())
MO = masks(FO)
R = {}
for k in names:
    R[k] = {'pct_espaco': cnt_single[k]/N_ALL*100, 'pct_sorteios': float(MO[k].mean()*100), 'n_sorteios': int(MO[k].sum())}
allo = np.ones(len(D), bool)
for k in names: allo &= MO[k]
m15o = MO['F1 soma 141-220']&MO['F2 pares 2-4']&MO['F3 baixas(1-30) 2-4']&MO['F4 consecutivos <=1']&MO['F5 linhas distintas >=4']
R['F1..F5 combinados'] = {'pct_espaco': cnt_15/N_ALL*100, 'pct_sorteios': float(m15o.mean()*100), 'n_sorteios': int(m15o.sum()), 'n_combinacoes': cnt_15}
R['F1..F6 combinados'] = {'pct_espaco': cnt_all/N_ALL*100, 'pct_sorteios': float(allo.mean()*100), 'n_sorteios': int(allo.sum()), 'n_combinacoes': cnt_all}
for k,v in R.items(): print(f"{k:28s} espaco={v['pct_espaco']:.3f}% sorteios={v['pct_sorteios']:.3f}% (n={v['n_sorteios']})")
json.dump(R, open(OUT,'w'), indent=0)
