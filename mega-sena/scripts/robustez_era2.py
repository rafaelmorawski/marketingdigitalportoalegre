import sys, json, numpy as np, pandas as pd
from scipy import stats
df = pd.read_pickle(sys.argv[1]); OUT=sys.argv[2]
D = df[[f'd{i}' for i in range(1,7)]].values.astype(int); conc=df.concurso.values; n=len(D)
X = np.zeros((n,60)); X[np.arange(n)[:,None], D-1]=1
i0 = int(np.where(conc==1140)[0][0]); E2 = X[i0:]; m = len(E2)
R = {}
# sub-blocks of era 2
B = np.array_split(np.arange(m), 4)
cnts = np.array([E2[b].sum(0) for b in B]); sizes=[len(b) for b in B]
R['subblocos'] = [{'de': int(conc[i0+b[0]]), 'ate': int(conc[i0+b[-1]]), 'n': len(b)} for b in B]
rho = np.array([[stats.spearmanr(cnts[a],cnts[b])[0] for b in range(4)] for a in range(4)])
R['rho_matriz'] = rho.round(3).tolist()
print("sub-blocos:", R['subblocos']); print("rho matrix:\n", rho.round(3))
zb = (cnts - 0.1*np.array(sizes)[:,None])/np.sqrt(0.09*np.array(sizes)[:,None])
for d in [10,11,53,27,35,21,55,12,26,15]:
    print(f"dezena {d:2d} z por sub-bloco: {zb[:,d-1].round(2).tolist()}  contagens {cnts[:,d-1].tolist()} (esp {[round(0.1*s,1) for s in sizes]})")
R['z_subblocos'] = {int(d): zb[:,d-1].round(2).tolist() for d in range(1,61)}
# leave-one-block-out: correlation of each block with the sum of the others
lobo = [float(stats.spearmanr(cnts[k], cnts.sum(0)-cnts[k])[0]) for k in range(4)]
R['lobo_rho'] = lobo; print("leave-one-block-out rho:", np.round(lobo,3))
# empirical Bayes shrinkage
O = E2.sum(0); p_obs = O/m
# variancia amostral de O_i/m: cada dezena sai com prob ~0,1 por concurso (Bernoulli) -> 0,09/m.
# A media das 60 taxas e exatamente 0,1 (6 dezenas por concurso), por isso a variancia entre dezenas
# e tomada em torno de 0,1 com divisor 60: E[media (f_i-0,1)^2] = tau^2 + (0,09 - tau^2)/m.
s2 = 0.09/m
V0 = float(np.mean((p_obs-0.1)**2))
tau2 = max((V0 - s2)/(1-1/m), 0)
w = tau2/(tau2+s2)
p_shr = 0.1 + w*(p_obs-0.1)
post_sd = np.sqrt(w*s2)
p_gt = stats.norm.sf((0.1 - p_shr)/post_sd)
alpha_eq = 0.09/tau2 if tau2>0 else np.inf
R['eb'] = {'tau': float(np.sqrt(tau2)), 'peso_dados': float(w), 'alpha_equivalente': float(alpha_eq), 'n_era2': int(m),
           'tabela': [{'dezena': int(i+1), 'obs': int(O[i]), 'p_obs': float(p_obs[i]), 'p_encolhida': float(p_shr[i]), 'P_taxa_maior_10pct': float(p_gt[i])} for i in range(60)]}
print(f"EB: tau={np.sqrt(tau2):.5f} (taxa real dp {np.sqrt(tau2)*100:.2f} p.p.) peso dos dados={w:.3f} alpha_eq={alpha_eq:.0f}")
order = np.argsort(-p_shr)
print("Top 12 encolhidas:", [(int(i+1), round(p_shr[i]*100,2), round(p_gt[i],3)) for i in order[:12]])
print("Bottom 8:", [(int(i+1), round(p_shr[i]*100,2), round(p_gt[i],3)) for i in order[-8:]])
# number 10 trajectory: rolling 300 counts in era 2
r10 = pd.Series(E2[:,9]).rolling(300).sum().dropna()
R['dez10_rolling300'] = {'min': float(r10.min()), 'max': float(r10.max()), 'esperado': 30.0, 'frac_acima_esperado': float((r10>30).mean())}
print("dezena 10 janela 300 na era2: min", r10.min(), "max", r10.max(), "frac>30:", round((r10>30).mean(),3))
# era 1 vs era2 for number 10, and CUSUM change point for 10 over full history
c10 = np.cumsum(X[:,9]-0.1)
k = int(np.argmin(c10)); R['dez10_cusum_min'] = {'concurso': int(conc[k]), 'valor': float(c10[k])}
print("CUSUM dezena 10: minimo em C", conc[k], "valor", round(c10[k],2), "final", round(c10[-1],2))
# Gains implied: inclusion-prob ratio for top-6 shrunk set
top6 = order[:6]; ratio = p_shr[top6]/0.1
R['top6_encolhidas'] = [int(i+1) for i in top6]
R['ganho_implicito'] = {'acertos_esperados': float(p_shr[top6].sum()), 'mult_sena_aprox': float(np.prod(ratio)), 'mult_quina_aprox': float(np.mean([np.prod(np.delete(ratio,j)) for j in range(6)])),
                        'mult_quadra_aprox': float(np.mean([np.prod(ratio[list(c)]) for c in __import__('itertools').combinations(range(6),4)]))}
print("top6 encolhidas:", R['top6_encolhidas'], R['ganho_implicito'])
# ternos (3 acertos) do top6 era na era 2 walk-forward vs esperado
json.dump(R, open(OUT,'w'), default=float, indent=0)
