# -*- coding: utf-8 -*-
"""Acrescenta a data/historico.csv e data/historico_ordem.csv os concursos que faltam, direto da API da Caixa (consulta por número;
o endpoint 'último resultado' atrasa). Para no primeiro concurso não publicado.
  python3 lab/atualizar_api.py"""
import csv, json, os, time, urllib.error, urllib.request
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://servicebus2.caixa.gov.br/portaldeloterias/api/lotomania/{}"
H, O = os.path.join(RAIZ, "data", "historico.csv"), os.path.join(RAIZ, "data", "historico_ordem.csv")

def busca(n):
    for t in range(4):
        try:
            with urllib.request.urlopen(URL.format(n), timeout=30) as r: d = json.load(r)
            if d.get("numero") != n: return None
            return d["dataApuracao"], [int(x) for x in d["listaDezenas"]], [int(x) for x in d["dezenasSorteadasOrdemSorteio"]]
        except urllib.error.HTTPError:          # concurso ainda não publicado
            return None
        except Exception:
            time.sleep(2 * (t + 1))
    raise RuntimeError(f"API não respondeu para o C{n}")

def ultimo(path): return max(int(r[0]) for r in list(csv.reader(open(path)))[1:])

if __name__ == "__main__":
    n = min(ultimo(H), ultimo(O)) + 1; novos = 0
    while True:
        r = busca(n)
        if not r: break
        data, dez, ordem = r
        assert len(set(dez)) == 20 and sorted(ordem) == sorted(dez), f"C{n}: dados inconsistentes"
        if ultimo(H) < n: csv.writer(open(H, "a", newline="")).writerow([n, data] + sorted(dez))
        if ultimo(O) < n: csv.writer(open(O, "a", newline="")).writerow([n, data] + ordem)
        novos += 1; n += 1
    print(f"{novos} concursos acrescentados; último publicado na API: C{n-1}")
