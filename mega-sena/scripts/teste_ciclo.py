import sys, json, numpy as np, pandas as pd
df = pd.read_pickle(sys.argv[1]); OUT=sys.argv[2]
D = df[[f'd{i}' for i in range(1,7)]].values.astype(int); conc=df.concurso.values; n=len(D)
seen=set(); hits_m=0; tot_m=0; hits_s=0; tot_s=0
by_k = {}
for t in range(n):
    if t>0:
        missing = set(range(1,61)) - seen
        if len(seen)==0: missing=set()  # inicio de ciclo: todas "faltam" -> nao informativo
        if missing:
            drawn = set(D[t].tolist())
            h = len(drawn & missing); hits_m += h; tot_m += len(missing)
            hs = len(drawn - missing); hits_s += hs; tot_s += 60-len(missing)
            k = len(missing); b = '1-3' if k<=3 else ('4-6' if k<=6 else ('7-12' if k<=12 else ('13-24' if k<=24 else '25+')))
            e = by_k.setdefault(b, [0,0]); e[0]+=h; e[1]+=k
    seen |= set(D[t].tolist())
    if len(seen)==60: seen=set()
pm = hits_m/tot_m; ps = hits_s/tot_s
se = np.sqrt(0.09/tot_m)
R = {'P_sai_faltante': pm, 'P_sai_ja_saiu': ps, 'n_faltante': tot_m, 'z_faltante_vs_10pct': (pm-0.1)/se,
     'por_qtd_faltantes': {b: {'taxa': v[0]/v[1], 'n': v[1], 'z': (v[0]/v[1]-0.1)/np.sqrt(0.09/v[1])} for b,v in by_k.items()}}
print(json.dumps(R, indent=1, default=float))
json.dump(R, open(OUT,'w'), default=float, indent=0)
