# -*- coding: utf-8 -*-
"""Projeção do próximo concurso pelos métodos de movimentação B1–B6 (lab/movimento.py) — teste forward pré-registrado.
  python3 lab/projecao.py prever 3007                     # usa SÓ concursos anteriores ao alvo; grava data/projecoes_previsoes.json
  python3 lab/projecao.py conferir 3007 "<20 dezenas>"     # acumula em data/projecoes_forward.csv
Regra (relatorios/PREREG_movimento.md): após 100 sorteios novos, um método só conta se |z| > 2,99 e replicar nas duas metades.
Uma previsão só é conferida se foi gerada antes do sorteio (campo gerado_em, UTC); previsão refeita depois não vale como teste."""
import csv, json, os, sys
from datetime import datetime, timezone
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "lab"))
from dados import carregar_historico
from movimento import METODOS, ordem, projecoes

PREV, LOG = os.path.join(RAIZ, "data", "projecoes_previsoes.json"), os.path.join(RAIZ, "data", "projecoes_forward.csv")

def prever(conc):
    h = carregar_historico(); cs = h["concursos"]; n = sum(1 for c in cs if c < conc)
    if n == 0 or cs[n - 1] != conc - 1:
        sys.exit(f"para projetar o C{conc} é preciso ter o C{conc-1} no histórico (último: C{cs[-1]})")
    *_, (t, notas) = projecoes(h["D"][:n], t0=n, seed=conc)
    rng = np.random.default_rng(conc); reg = {}
    for m in METODOS:
        o = ordem(notas[m], rng); reg[m] = {"top20": sorted(int(x) for x in o[:20]), "top50": sorted(int(x) for x in o[:50])}
    prev = json.load(open(PREV, encoding="utf-8")) if os.path.exists(PREV) else {}
    if str(conc) in prev:
        sys.exit(f"já existe projeção registrada para o C{conc} (gerada em {prev[str(conc)]['gerado_em']}); não sobrescrevo")
    prev[str(conc)] = {"dados_ate": cs[n - 1], "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "metodos": reg}
    json.dump(prev, open(PREV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"projeção do C{conc} registrada (dados até C{cs[n-1]}, {prev[str(conc)]['gerado_em']})")
    for m in METODOS: print(f"  {m:14s} top-20: {' '.join(f'{x:02d}' for x in reg[m]['top20'])}")

def conferir(conc, dezenas, data_sorteio=None):
    prev = json.load(open(PREV, encoding="utf-8")).get(str(conc))
    if not prev: sys.exit(f"não há projeção registrada para o C{conc}")
    if data_sorteio:
        dia = datetime.strptime(data_sorteio, "%d/%m/%Y").date(); ger = datetime.strptime(prev["gerado_em"][:10], "%Y-%m-%d").date()
        if ger > dia: sys.exit(f"projeção do C{conc} foi gerada em {ger}, depois do sorteio ({dia}): não vale como teste forward")
    r = {int(x) for x in dezenas.replace(",", " ").split()}
    if len(r) != 20: sys.exit("são precisas 20 dezenas distintas")
    lin = [conc] + [v for m in METODOS for v in (len(r & set(prev["metodos"][m]["top20"])), len(r & set(prev["metodos"][m]["top50"])))]
    novo = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if novo: w.writerow(["concurso"] + [f"{m.split()[0]}_{k}" for m in METODOS for k in ("top20", "top50")])
        if novo or str(conc) not in {row[0] for row in csv.reader(open(LOG))}: w.writerow(lin)
    d = list(csv.DictReader(open(LOG))); n = len(d)
    print(f"C{conc}: acertos do top-20 (esperado 4,00) e do top-50 (esperado 10,00) — acumulado em {n} sorteio(s)")
    for m in METODOS:
        c = m.split()[0]; a = np.mean([int(x[f"{c}_top20"]) for x in d]); b = np.mean([int(x[f"{c}_top50"]) for x in d])
        print(f"  {m:14s} agora {lin[1 + 2*METODOS.index(m)]:2d} / {lin[2 + 2*METODOS.index(m)]:2d} | média {a:.2f} (z {(a-4)/(1.6081/np.sqrt(n)):+.2f}) / {b:.2f} (z {(b-10)/(2.0101/np.sqrt(n)):+.2f})")

if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "prever": prever(int(sys.argv[2]))
    elif len(sys.argv) >= 4 and sys.argv[1] == "conferir": conferir(int(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    else: sys.exit(__doc__)
