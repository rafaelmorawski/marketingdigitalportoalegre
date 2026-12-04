# -*- coding: utf-8 -*-
"""Movimentação sorteio a sorteio e projeção do próximo (pré-registro: relatorios/PREREG_movimento.md).
  python3 lab/movimento.py [S]     # família A (nulo com S históricos sintéticos, padrão 200) + família B (walk-forward) + calibração
As funções `projecoes` e `ordem` são reutilizadas por lab/projecao.py para projetar o próximo concurso."""
import os, sys
import numpy as np
from scipy.stats import spearmanr, norm
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "lab"))
from dados import carregar_historico

METODOS = ["B1 análogos-1", "B2 análogos-3", "B3 markov", "B4 rotação", "B5 ritmo", "B6 conjunto"]
K_ANALOGOS, G_MAX, T0 = 50, 60, 500
IDX = np.arange(100)
ROT = (IDX[None, :] + np.arange(1, 100)[:, None]) % 100                     # ROT[k-1, a] = a + k (mod 100)
TORO = np.array([((IDX // 10 + dr) % 10) * 10 + (IDX % 10 + dc) % 10
                 for dr in range(10) for dc in range(10) if (dr, dc) != (0, 0)])  # volante 10×10 com volta

def ordem(nota, rng):
    """As 100 dezenas da maior para a menor nota, com desempate ALEATÓRIO."""
    return np.lexsort((rng.random(100), -np.asarray(nota, float)))

def projecoes(D, t0=T0, seed=0):
    """Gera (t, notas) para t = t0..len(D): notas[m] dá uma nota a cada dezena para o sorteio de índice t, usando só D[:t].
    t = len(D) é o próximo sorteio, ainda não realizado."""
    D = np.asarray(D, dtype=np.float32); N = len(D); rng = np.random.default_rng(seed)
    C = np.zeros((100, 100)); n_orig = np.zeros(100)                         # transições (t-1 -> t) já vistas
    num, den = np.zeros(G_MAX + 1), np.zeros(G_MAX + 1)                      # taxa de sair por atraso
    ultimo = np.full(100, -1); ultimo[D[0] > 0] = 0
    for t in range(1, N + 1):
        if t >= t0:
            u = D[t - 1]; notas = {}
            sim = D[:t - 1] @ u                                              # análogos: s = 0..t-2 (sucessor s+1 <= t-1)
            esc = np.lexsort((rng.random(len(sim)), -sim))[:K_ANALOGOS]
            notas["B1 análogos-1"] = D[esc + 1].sum(0)
            sim3 = D[2:t - 1] @ D[t - 1] + D[1:t - 2] @ D[t - 2] + D[0:t - 3] @ D[t - 3]   # s = 2..t-2
            esc = np.lexsort((rng.random(len(sim3)), -sim3))[:K_ANALOGOS]
            notas["B2 análogos-3"] = D[esc + 3].sum(0)
            lift = np.divide(C, n_orig[:, None], out=np.full((100, 100), 0.2), where=n_orig[:, None] > 0) - 0.2
            notas["B3 markov"] = u @ lift
            R = C[IDX[None, :], ROT].sum(1)
            k = int(np.lexsort((rng.random(99), -R))[0]) + 1
            notas["B4 rotação"] = u[(IDX - k) % 100]
            g = np.where(ultimo < 0, G_MAX, np.minimum(t - 1 - ultimo, G_MAX))
            h = np.divide(num, den, out=np.full(G_MAX + 1, 0.2), where=den > 0)
            notas["B5 ritmo"] = h[g]
            postos = [np.lexsort((rng.random(100), notas[m])).argsort() for m in METODOS[:5]]
            notas["B6 conjunto"] = np.mean(postos, 0)
            yield t, notas
        if t == N: break
        C += np.outer(D[t - 1], D[t]); n_orig += D[t - 1]                    # só agora o sorteio t entra no estado
        g = np.where(ultimo < 0, G_MAX, np.minimum(t - 1 - ultimo, G_MAX))
        np.add.at(den, g, 1); np.add.at(num, g, D[t])
        ultimo[D[t] > 0] = t

def backtest(D, t0=T0, seed=0):
    """Acertos do top-20 e do top-50 de cada método em cada sorteio t0..N-1."""
    D = np.asarray(D); rng = np.random.default_rng(seed + 1); h20 = {m: [] for m in METODOS}; h50 = {m: [] for m in METODOS}
    for t, notas in projecoes(D, t0, seed):
        if t == len(D): break
        for m, v in notas.items():
            o = ordem(v, rng); h20[m].append(int(D[t][o[:20]].sum())); h50[m].append(int(D[t][o[:50]].sum()))
    return {m: np.array(v) for m, v in h20.items()}, {m: np.array(v) for m, v in h50.items()}

def estat_A(D):
    D = np.asarray(D, np.float32); N = len(D); o = {}
    C = D[:-1].T @ D[1:]; E4 = 4.0 * (N - 1)
    R = C[IDX[None, :], ROT].sum(1); o["A1 rotação numérica"] = ((R - E4) ** 2 / E4).sum()
    T = C[IDX[None, :], TORO].sum(1); o["A2 rotação no volante"] = ((T - E4) ** 2 / E4).sum()
    E = np.outer(D[:-1].sum(0), D[1:].sum(0)) / (N - 1); o["A3 transição dezena→dezena"] = ((C - E) ** 2 / E).sum()
    num, den = np.zeros(31), np.zeros(31); ultimo = np.full(100, -1); ultimo[D[0] > 0] = 0
    for t in range(1, N):
        ok = ultimo >= 0; g = np.minimum(t - 1 - ultimo[ok], 30)
        np.add.at(den, g, 1); np.add.at(num, g, D[t][ok]); ultimo[D[t] > 0] = t
    o["A4 ritmo: taxa por atraso"] = ((num - 0.2 * den) ** 2 / (0.16 * den)).sum()
    a, b = [], []
    for d in range(100):
        gp = np.diff(np.flatnonzero(D[:, d])); a += list(gp[:-1]); b += list(gp[1:])
    o["A5 ritmo: atrasos seguidos"] = spearmanr(a, b)[0]
    P = D.T @ D; tri = P[np.triu_indices(100, 1)]; o["A6 pares: dispersão"] = tri.var() / tri.mean()
    return o, R, num, den

def sintetico(N, rng):
    D = np.zeros((N, 100), np.int8); np.put_along_axis(D, np.argsort(rng.random((N, 100)), 1)[:, :20], 1, 1); return D

if __name__ == "__main__":
    S = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    h = carregar_historico(); D = h["D"].astype(np.int8); N = len(D); cs = h["concursos"]
    lim_p = 0.05 / 18; lim_z = norm.isf(lim_p / 2)
    print(f"C{cs[0]}–C{cs[-1]} ({N} sorteios) | 18 testes | Bonferroni p < {lim_p:.4f} (|z| > {lim_z:.2f})\n")
    real, R, num, den = estat_A(D); rng = np.random.default_rng(20261204); nulo = {k: [] for k in real}
    for _ in range(S):
        for k, v in estat_A(sintetico(N, rng))[0].items(): nulo[k].append(v)
    print("FAMÍLIA A — a movimentação passa do acaso?")
    print(f"  {'teste':30s} {'real':>11s} {'média nulo':>11s} {'p':>7s}")
    for k, v in real.items():
        nv = np.array(nulo[k]); mu = nv.mean(); p = (1 + (np.abs(nv - mu) >= abs(v - mu)).sum()) / (S + 1)
        print(f"  {k:30s} {v:11.4f} {mu:11.4f} {p:7.3f}{'  <-- PASSA' if p < lim_p else ''}")
    zr = (R - 4 * (N - 1)) / np.sqrt(4 * (N - 1)); kmax = int(np.argmax(np.abs(zr)))
    print(f"  deslocamento numérico mais desviado: +{kmax+1} (z {zr[kmax]:+.2f}; entre 99, o maior |z| esperado ≈ 2,5–3)")
    print("  taxa de sair por atraso (0, 1, 2, 5, 10, 20, 30+ sorteios sem sair):", [round(float(num[g] / den[g]), 4) for g in (0, 1, 2, 5, 10, 20, 30)])
    h20, h50 = backtest(D)
    n = len(h20[METODOS[0]]); meio = n // 2
    print(f"\nFAMÍLIA B — projeções walk-forward C{cs[T0]}–C{cs[-1]} (n = {n}); esperado top-20 = 4,00 e top-50 = 10,00")
    print(f"  {'método':16s} {'top-20':>7s} {'z':>6s} {'1ª metade':>10s} {'2ª metade':>10s} | {'top-50':>7s} {'z':>6s} {'1ª met.':>8s} {'2ª met.':>8s} | {'C2989–C3006':>12s}")
    sd20, sd50 = 1.6081, 2.0101
    for m in METODOS:
        a, b = h20[m], h50[m]; z20 = (a.mean() - 4) / (sd20 / np.sqrt(n)); z50 = (b.mean() - 10) / (sd50 / np.sqrt(n))
        flag = "  <-- PASSA" if max(abs(z20), abs(z50)) > lim_z else ""
        print(f"  {m:16s} {a.mean():7.3f} {z20:+6.2f} {a[:meio].mean():10.3f} {a[meio:].mean():10.3f} | {b.mean():7.3f} {z50:+6.2f} {b[:meio].mean():8.3f} {b[meio:].mean():8.3f} | {a[-18:].mean():5.2f} / {b[-18:].mean():5.2f}{flag}")
    print("\nCALIBRAÇÃO: os mesmos métodos num histórico uniforme sintético do mesmo tamanho (deve dar ≈ 4,00 e 10,00)")
    c20, c50 = backtest(sintetico(N, np.random.default_rng(7)), seed=3)
    print("  " + " | ".join(f"{m.split()[0]} {c20[m].mean():.3f}/{c50[m].mean():.3f}" for m in METODOS))
