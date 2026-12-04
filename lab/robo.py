# -*- coding: utf-8 -*-
"""Robô operacional do laboratório (automação, não previsão). Fluxo da seção 7 do CLAUDE.md, sem intervenção.
Fontes de resultado, nesta ordem: (1) --concurso/--dezenas; (2) concursos que já estão na planilha (data/Lotomania.csv) ou em
data/extras.csv e ainda não estão no ledger; (3) a API da Caixa, consultada pelo número do concurso. A API pode responder 403 a
datacenters: o robô avisa e segue com o que tiver.
Para cada concurso pendente, em ordem: confere a grade vigente por grupo (ledger, ciclo, relatorios/C<n>.md), acompanha os grupos
K10, R10 e J+5, e confere as previsões registradas ANTES do sorteio (lente coluna±10 e projeções B1–B6 de lab/projecao.py).
Depois do ÚLTIMO pendente: painel de predição, semáforos e o registro das previsões do concurso seguinte. Só nesse momento, para
que nenhuma previsão seja feita para um sorteio já conhecido.
  python3 lab/robo.py              # opera
  python3 lab/robo.py --dry-run    # só mostra o que faria
  python3 lab/robo.py --sem-api    # só planilha/extras
  python3 lab/robo.py --concurso 3007 --dezenas "..." --data 04/12/2026"""
import argparse, csv, glob, json, os, re, subprocess, sys, urllib.error, urllib.request
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "lab"))
URL = "https://servicebus2.caixa.gov.br/portaldeloterias/api/lotomania/"
EXTRAS = {"K10": ("jogos_C2989_K10.json", "acompanhamento: cobertura otimizada (3 bancos)"),
          "R10": ("jogos_C2989_R10.json", "acompanhamento: relógio + apoio otimizado"),
          "J+5": ("jogos_J_mais5.json", "acompanhamento: 5 jogos novos complementares ao J")}

def caminho(*p): return os.path.join(RAIZ, *p)

class APIIndisponivel(Exception): pass

def api(n):
    """(n, data, dezenas) se o concurso n foi publicado; None se ainda não saiu (404/500); APIIndisponivel se bloqueada."""
    try:
        with urllib.request.urlopen(URL + str(n), timeout=30) as r: d = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429): raise APIIndisponivel(f"API da Caixa recusou o acesso (HTTP {e.code})")
        return None
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        raise APIIndisponivel(f"API da Caixa indisponível ({e})")
    if d.get("numero") != n: return None
    return n, d["dataApuracao"], " ".join(sorted(d["listaDezenas"]))

def ultimo_no_ledger():
    f = caminho("data", "ledger_grupos.csv")
    return max((int(r["concurso"]) for r in csv.DictReader(open(f, encoding="utf-8"))), default=0)

def pendentes_locais(desde):
    from dados import carregar_historico
    h = carregar_historico()
    return [(c, d, " ".join(f"{x:02d}" for x in sorted(dz))) for c, d, dz in zip(h["concursos"], h["datas"], h["dezenas"]) if c > desde]

def jogos_do_concurso(n):
    """jogos_C<n>.json se existir; senão a grade vigente mais recente (mantém a grade)."""
    exato = caminho("data", f"jogos_C{n}.json")
    if os.path.exists(exato): return exato
    cand = sorted((int(re.findall(r"C(\d+)\.json", f)[0]), f) for f in glob.glob(caminho("data", "jogos_C[0-9]*.json"))
                  if re.search(r"C\d+\.json$", f))
    return [f for k, f in cand if k <= n][-1]

def acompanhar_extras(n, dezenas):
    """Grupos acompanhados a cada sorteio (sem saber se foram apostados): uma linha por grupo no ledger, sem duplicar."""
    r = {int(x) for x in dezenas.split()}; lp = caminho("data", "ledger_grupos.csv")
    ja = {(row[0], row[1]) for row in list(csv.reader(open(lp, encoding="utf-8")))[1:]}
    linhas = []
    for gid, (arq, obs) in EXTRAS.items():
        f = caminho("data", arq)
        if not os.path.exists(f): continue
        ac = [len(r & set(v)) for v in json.load(open(f, encoding="utf-8"))["jogos"].values()]
        linhas.append(f"| {gid} | {len(ac)} | {max(ac)} | {np.mean(ac):.2f} |")
        if (str(n), gid) not in ja:
            with open(lp, "a", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow([n, gid, len(ac), max(ac), round(float(np.mean(ac)), 2), obs])
    return ["| Grupo | Jogos | Melhor | Média |", "|---|---|---|---|"] + linhas

def rodar(cmd):
    p = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True)
    return (p.stdout + p.stderr).strip()

def processar(n, data, dez, dry):
    jogos = jogos_do_concurso(n)
    print(f"Concurso: C{n} ({data}) {dez} | grade: {os.path.relpath(jogos, RAIZ)}")
    if dry: return []
    out = [f"## C{n} ({data}): {dez}", "", rodar([sys.executable, "lab/conferir.py", "--concurso", str(n), "--dezenas", dez,
                                                   "--data", data, "--jogos", jogos]), "", "### Grupos acompanhados"] + acompanhar_extras(n, dez)
    lp = caminho("data", "lentes_previsoes.json")
    if os.path.exists(lp) and str(n) in json.load(open(lp)):
        out += ["", "### Lente coluna±10 (registrada antes do sorteio)", rodar([sys.executable, "lab/lentes_forward.py", "conferir", str(n), dez])]
    pp = caminho("data", "projecoes_previsoes.json")
    if os.path.exists(pp) and str(n) in json.load(open(pp, encoding="utf-8")):
        out += ["", "### Projeções B1–B6 (registradas antes do sorteio)", rodar([sys.executable, "lab/projecao.py", "conferir", str(n), dez, data])]
    return out + [""]

def finalizar(n):
    painel = rodar([sys.executable, "lab/painel_predicao.py", "--csv", "data/Lotomania.csv",
                    "--extras-file", "data/extras.csv", "--log", "data/painel_log.csv"])
    rodar([sys.executable, "lab/semaforo.py"])
    return ["## Painel de predição (histórico até C%d)" % n, "\n".join(painel.splitlines()[-5:]), "",
            "## Semáforos", f"Painel em relatorios/SEMAFORO_C{n}.md (nenhuma hipótese do painel está confirmada).", "",
            f"## Previsões registradas para o C{n + 1} (antes do sorteio)",
            rodar([sys.executable, "lab/lentes_forward.py", "prever", str(n + 1)]),
            rodar([sys.executable, "lab/projecao.py", "prever", str(n + 1)]), "",
            "Nada aqui prevê o sorteio: as previsões existem para serem testadas (CLAUDE.md, seções 6 e 10)."]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--sem-api", action="store_true")
    ap.add_argument("--concurso", type=int); ap.add_argument("--dezenas"); ap.add_argument("--data", default="")
    a = ap.parse_args(); desde = ultimo_no_ledger()
    if a.concurso and a.dezenas:
        pend = [(a.concurso, a.data, a.dezenas)] if a.concurso > desde else []
    else:
        pend = pendentes_locais(desde)
        if not a.sem_api:
            n = max([desde] + [p[0] for p in pend]) + 1
            try:
                while True:
                    r = api(n)
                    if not r: break
                    pend.append(r); n += 1
            except APIIndisponivel as e:
                print(f"AVISO: {e}. Sigo com a planilha/extras; para um resultado novo, envie a planilha ou use --concurso/--dezenas.")
    if not pend:
        print(f"Nada novo: o ledger já tem até C{desde}."); return
    out = [f"# Robô — C{pend[0][0]} a C{pend[-1][0]}", ""]
    for p in pend: out += processar(*p, a.dry_run)
    if a.dry_run: print("(dry-run: nada foi gravado)"); return
    out += finalizar(pend[-1][0])
    rel = caminho("relatorios", f"ROBO_C{pend[-1][0]}.md"); open(rel, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out)); print("\nRelatório:", os.path.relpath(rel, RAIZ))

if __name__ == "__main__":
    main()
