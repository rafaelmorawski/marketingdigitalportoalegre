import sys, json, pandas as pd, numpy as np
from collections import Counter
df = pd.read_pickle(sys.argv[1]); out = sys.argv[2]
c = pd.DataFrame({
 'concurso': df['Concurso'].astype(int),
 'data': df['data'],
})
for i in range(6): c[f'd{i+1}'] = df[f'Bola{i+1}'].astype(int)
c['w6']=df['Ganhadores 6 acertos'].astype(int); c['w5']=df['Ganhadores 5 acertos'].astype(int); c['w4']=df['Ganhadores 4 acertos'].astype(int)
c['r6']=df['Rateio 6 acertos__num']; c['r5']=df['Rateio 5 acertos__num']; c['r4']=df['Rateio 4 acertos__num']
c['acum6']=df['Acumulado 6 acertos__num']; c['arrec']=df['Arrecadação Total__num']; c['estim']=df['Estimativa prêmio__num']
c['acum_virada']=df['Acumulado Sorteio Especial Mega da Virada__num']
c['cidade']=df['Cidade / UF']; c['obs']=df['Observação']
c.to_pickle(out+'/clean.pkl'); c.drop(columns=['obs']).to_csv(out+'/clean.csv', index=False)
# calendar profile
c['ano']=c.data.dt.year; c['dow']=c.data.dt.dayofweek  # 0=Mon
names=['seg','ter','qua','qui','sex','sab','dom']
tab = pd.crosstab(c.ano, c.dow).rename(columns=dict(enumerate(names)))
print(tab.to_string())
print("draws per year:", c.groupby('ano').size().to_dict())
# special: 31/12 and 01/01
sp = c[((c.data.dt.month==12)&(c.data.dt.day==31))|((c.data.dt.month==1)&(c.data.dt.day==1))]
print(sp[['concurso','data','w6','r6','acum_virada','estim','arrec']].to_string())
# 1-day gaps
g = c.data.diff().dt.days
print("1-day gaps:", c.loc[g==1, ['concurso','data']].to_string())
# 30 anos
print(c.loc[c.concurso.between(3005,3012), ['concurso','data','w6','r6','estim','arrec']].to_string())
