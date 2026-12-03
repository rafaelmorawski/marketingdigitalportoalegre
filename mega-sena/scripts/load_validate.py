import sys, re, json
import pandas as pd, numpy as np
from collections import Counter
src, outdir = sys.argv[1], sys.argv[2]
df = pd.read_excel(src, sheet_name=0, dtype=object)
print("shape", df.shape)
print("columns", list(df.columns))
cols = list(df.columns)
B = ['Bola1','Bola2','Bola3','Bola4','Bola5','Bola6']
# types
for c in cols:
    vals = df[c]
    types = Counter(type(v).__name__ for v in vals)
    nnull = vals.isna().sum()
    print(f"{c!r}: types={dict(types)} nulls={nnull}")
# concurso
conc = df['Concurso'].astype(int)
print("concurso min/max", conc.min(), conc.max(), "unique", conc.nunique(), "consecutive", (conc.diff().dropna()==1).all())
# balls
balls = df[B].astype(int).values
print("ball range", balls.min(), balls.max())
dup_in_draw = [(int(conc[i]), list(balls[i])) for i in range(len(balls)) if len(set(balls[i]))!=6]
print("draws with repeated ball:", dup_in_draw[:10], len(dup_in_draw))
sorted_rows = np.all(np.diff(balls, axis=1) > 0, axis=1)
print("rows already sorted ascending:", sorted_rows.sum(), "of", len(balls))
unsorted_idx = np.where(~sorted_rows)[0]
print("first unsorted examples:", [(int(conc[i]), list(balls[i])) for i in unsorted_idx[:15]])
if len(unsorted_idx):
    print("unsorted concurso range:", int(conc[unsorted_idx].min()), int(conc[unsorted_idx].max()))
# dates
d = pd.to_datetime(df['Data do Sorteio'], format='%d/%m/%Y', errors='coerce')
print("date parse failures:", d.isna().sum(), df.loc[d.isna(),'Data do Sorteio'].tolist()[:5])
print("date range", d.min(), d.max())
dd = d.diff().dt.days
print("non-monotonic dates:", (dd<0).sum(), "same-day consecutive draws:", (dd==0).sum())
print("gap days distribution:", dd.value_counts().sort_index().to_dict())
big = df.loc[dd>7, ['Concurso','Data do Sorteio']]
big = big.assign(gap=dd[dd>7])
print("gaps > 7 days:\n", big.to_string())
# money parse
money_cols = [c for c in cols if c.startswith('Rateio') or c.startswith('Acumulado') or c.startswith('Arrecada') or c.startswith('Estimativa')]
def parse_money(v):
    if v is None or (isinstance(v,float) and np.isnan(v)): return np.nan
    if isinstance(v,(int,float)): return float(v)
    s = str(v).strip().replace('R$','').replace(' ','').replace('\xa0','')
    if s=='' : return np.nan
    s = s.replace('.','').replace(',','.')
    try: return float(s)
    except: return ('BAD', v)
bad = {}
for c in money_cols:
    parsed = df[c].map(parse_money)
    b = [x for x in parsed if isinstance(x, tuple)]
    if b: bad[c]=b[:5]
    df[c+'__num'] = [np.nan if isinstance(x,tuple) else x for x in parsed]
print("money parse problems:", bad)
for c in money_cols:
    s = df[c+'__num']
    print(f"{c}: zeros={int((s==0).sum())} nan={int(s.isna().sum())} first_nonzero_conc={int(conc[s>0].min()) if (s>0).any() else None} max={s.max():,.2f}")
# winners columns
for c in ['Ganhadores 6 acertos','Ganhadores 5 acertos','Ganhadores 4 acertos']:
    s = pd.to_numeric(df[c], errors='coerce')
    print(c, "nan", s.isna().sum(), "min", s.min(), "max", s.max(), "zeros", (s==0).sum())
# Cidade/UF
cu = df['Cidade / UF']
print("Cidade/UF non-null:", cu.notna().sum())
print("sample cidade:", cu.dropna().head(30).tolist())
print("sample cidade (late):", cu.dropna().tail(30).tolist())
# Observacao
ob = df['Observação']
print("Observação non-null:", ob.notna().sum())
for i in ob.dropna().index[:40]:
    print(int(conc[i]), d[i].date(), repr(ob[i])[:200])
df['data'] = d
df.to_pickle(outdir + '/raw_parsed.pkl')
