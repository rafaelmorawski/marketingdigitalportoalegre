#!/usr/bin/env python3
"""
verificar_palpites.py — verifica, corrige e diagnostica palpites de
Lotofácil, Lotomania ou Mega-Sena, e gera um certificado Lean 4.

Uso:
  python3 verificar_palpites.py --modalidade lotofacil --jogos jogos.txt \
      [--historico resultados.csv|.xlsx] [--alegacoes alegacoes.json] \
      [--saida pasta] [--controles 2000] [--semente 42] [--rodar-lean]

A modalidade é obrigatória. Sem ela o script pergunta (se houver terminal)
ou para com erro: nunca supõe a modalidade.

Saídas em --saida (padrão ./verificacao):
  relatorio.md      diagnóstico legível (validação, probabilidades, backtest,
                    controle aleatório, redundância, estrutura, sugestões)
  resultado.json    os mesmos números em formato de máquina
  Verificacao.lean  certificado: cada alegação vira teorema provado por decide
  jogos_corrigidos.txt  só quando houve correção mecânica possível
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import shutil
import statistics
import subprocess
import sys
from dataclasses import dataclass, field
from itertools import combinations
from math import comb
from pathlib import Path

# ---------------------------------------------------------------- regras ---


@dataclass(frozen=True)
class Modalidade:
    chave: str
    nome: str
    lean: str  # identificador no Loterias.lean
    menor: int
    maior: int
    sorteadas: int
    min_aposta: int
    max_aposta: int
    faixas: tuple[int, ...]

    @property
    def universo(self) -> int:
        return self.maior - self.menor + 1

    def dezenas(self) -> range:
        return range(self.menor, self.maior + 1)


MODALIDADES = {
    "lotofacil": Modalidade("lotofacil", "Lotofácil", "lotofacil", 1, 25, 15, 15, 20,
                            (15, 14, 13, 12, 11)),
    "lotomania": Modalidade("lotomania", "Lotomania", "lotomania", 0, 99, 20, 50, 50,
                            (20, 19, 18, 17, 16, 15, 0)),
    "megasena": Modalidade("megasena", "Mega-Sena", "megasena", 1, 60, 6, 6, 20,
                           (6, 5, 4)),
}
SINONIMOS = {
    "lotofacil": "lotofacil", "lotofácil": "lotofacil", "lf": "lotofacil", "1": "lotofacil",
    "lotomania": "lotomania", "lm": "lotomania", "2": "lotomania",
    "megasena": "megasena", "mega-sena": "megasena", "mega": "megasena", "ms": "megasena",
    "3": "megasena",
}
PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71,
          73, 79, 83, 89, 97}


def resolver_modalidade(valor: str | None) -> Modalidade:
    if valor is None:
        if not sys.stdin.isatty():
            sys.exit("ERRO: informe --modalidade (lotofacil | lotomania | megasena). "
                     "O script não supõe a modalidade.")
        print("Qual modalidade será analisada?\n  1) Lotofácil\n  2) Lotomania\n  3) Mega-Sena")
        valor = input("> ").strip()
    chave = SINONIMOS.get(valor.strip().lower())
    if chave is None:
        sys.exit(f"ERRO: modalidade desconhecida: {valor!r}. Use lotofacil, lotomania ou megasena.")
    return MODALIDADES[chave]


# ------------------------------------------------------------- leitura ---

NUM = re.compile(r"\d+")


def ler_jogos(caminho: Path) -> list[list[int]]:
    """Um jogo por linha; números separados por espaço, vírgula, ; ou -.
    Linhas vazias e comentários (#) são ignorados. A ordem é preservada
    (inclusive repetições) para que a validação as encontre."""
    jogos = []
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        linha = linha.split("#", 1)[0].strip()
        if not linha:
            continue
        jogos.append([int(x) for x in NUM.findall(linha)])
    return jogos


def _linhas_planilha(caminho: Path) -> list[list[str]]:
    if caminho.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl  # noqa: PLC0415

        wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
        ws = wb.active
        return [["" if c is None else str(c) for c in row] for row in ws.iter_rows(values_only=True)]
    texto = caminho.read_text(encoding="utf-8-sig", errors="replace")
    try:
        dialeto = csv.Sniffer().sniff(texto[:4096], delimiters=",;\t ")
    except csv.Error:
        dialeto = csv.excel
    return [row for row in csv.reader(texto.splitlines(), dialeto)]


def ler_historico(caminho: Path, m: Modalidade) -> tuple[list[tuple[int, list[int]]], list[str]]:
    """Devolve [(concurso, dezenas)] em ordem crescente de concurso, e avisos.
    Aceita: cabeçalho com colunas 'Concurso' e 'Bola1..BolaN' (planilha da Caixa),
    ou linhas só com números (N dezenas, ou concurso + N dezenas)."""
    linhas = _linhas_planilha(caminho)
    avisos: list[str] = []
    sorteios: list[tuple[int, list[int]]] = []
    col_bolas: list[int] = []
    col_conc: int | None = None
    inicio = 0
    if linhas:
        cab = [c.strip().lower() for c in linhas[0]]
        col_bolas = [i for i, c in enumerate(cab) if re.match(r"^(bola|dezena|d)\s*\d+$", c)]
        col_conc = next((i for i, c in enumerate(cab) if c.startswith("concurso")), None)
        if col_bolas or col_conc is not None or not any(NUM.fullmatch(c.strip() or "x") for c in cab):
            inicio = 1
    for n_linha, row in enumerate(linhas[inicio:], start=inicio + 1):
        if not any(str(c).strip() for c in row):
            continue
        if col_bolas:
            try:
                dez = [int(float(row[i])) for i in col_bolas if str(row[i]).strip()]
                conc = int(float(row[col_conc])) if col_conc is not None else len(sorteios) + 1
            except (ValueError, IndexError):
                avisos.append(f"linha {n_linha} ignorada (não numérica)")
                continue
        else:
            celulas = [c for c in row if not re.search(r"[/:]", str(c))]  # descarta datas/horas
            nums = [int(x) for c in celulas for x in NUM.findall(str(c))]
            if len(nums) == m.sorteadas + 1:
                conc, dez = nums[0], nums[1:]
            elif len(nums) == m.sorteadas:
                conc, dez = len(sorteios) + 1, nums
            else:
                avisos.append(f"linha {n_linha} ignorada ({len(nums)} números; esperado "
                              f"{m.sorteadas} ou {m.sorteadas + 1})")
                continue
        if len(dez) != m.sorteadas or len(set(dez)) != m.sorteadas or \
                any(d < m.menor or d > m.maior for d in dez):
            avisos.append(f"linha {n_linha} (concurso {conc}) ignorada: sorteio inválido para "
                          f"{m.nome}: {dez}")
            continue
        sorteios.append((conc, sorted(dez)))
    sorteios.sort(key=lambda s: s[0])
    return sorteios, avisos


# ----------------------------------------------------------- matemática ---


def favoraveis(m: Modalidade, t: int, k: int) -> int:
    if k > m.sorteadas:
        return 0
    return comb(t, k) * comb(m.universo - t, m.sorteadas - k)


def total(m: Modalidade) -> int:
    return comb(m.universo, m.sorteadas)


def prob_faixas(m: Modalidade, t: int) -> dict[int, float]:
    return {k: favoraveis(m, t, k) / total(m) for k in m.faixas}


def prob_premio(m: Modalidade, t: int) -> float:
    return sum(prob_faixas(m, t).values())


def acertos(jogo, sorteio) -> int:
    return len(set(jogo) & set(sorteio))


def apostas_simples(m: Modalidade, t: int) -> int:
    """Quantas apostas mínimas equivalem a um jogo de t dezenas (custo relativo)."""
    return comb(t, m.min_aposta)


# ------------------------------------------------------------- validação ---


@dataclass
class Problema:
    jogo: int
    tipo: str
    detalhe: str
    corrigivel: bool = False


def validar(m: Modalidade, jogos: list[list[int]]) -> tuple[list[Problema], list[list[int] | None]]:
    """Lista problemas e devolve a versão mecanicamente corrigida de cada jogo
    (None se não houver correção segura sem escolher dezenas pelo usuário)."""
    probs: list[Problema] = []
    corrigidos: list[list[int] | None] = []
    vistos: dict[tuple, int] = {}
    for i, j in enumerate(jogos, start=1):
        fora = [x for x in j if x < m.menor or x > m.maior]
        rep = sorted({x for x in j if j.count(x) > 1})
        unico = sorted(set(x for x in j if m.menor <= x <= m.maior))
        if m.chave == "lotomania" and 100 in j:
            probs.append(Problema(i, "faixa", "100 não existe na Lotomania; a dezena '00' é 0"))
        if fora:
            probs.append(Problema(i, "faixa", f"fora de {m.menor:02d}–{m.maior:02d}: {fora}"))
        if rep:
            probs.append(Problema(i, "repetição", f"dezenas repetidas: {rep}",
                                  corrigivel=m.min_aposta <= len(unico) <= m.max_aposta))
        if not (m.min_aposta <= len(unico) <= m.max_aposta):
            probs.append(Problema(i, "tamanho",
                                  f"{len(unico)} dezenas distintas válidas; a {m.nome} aceita "
                                  f"{m.min_aposta}" + (f"–{m.max_aposta}" if m.max_aposta != m.min_aposta else "")))
        ok = m.min_aposta <= len(unico) <= m.max_aposta
        corrigidos.append(unico if ok else None)
        chave = tuple(unico)
        if ok and chave in vistos:
            probs.append(Problema(i, "duplicado", f"igual ao jogo {vistos[chave]} (aposta paga duas vezes)",
                                  corrigivel=True))
            corrigidos[-1] = None
        elif ok:
            vistos[chave] = i
    return probs, corrigidos


# ------------------------------------------------------------- análises ---


def estrutura(m: Modalidade, jogo: list[int]) -> dict[str, int]:
    s = sorted(jogo)
    seq = max_seq = 1
    for a, b in zip(s, s[1:]):
        seq = seq + 1 if b == a + 1 else 1
        max_seq = max(max_seq, seq)
    e = {"soma": sum(s), "pares": sum(1 for x in s if x % 2 == 0),
         "primos": sum(1 for x in s if x in PRIMOS), "maior_sequencia": max_seq}
    if m.chave == "lotofacil":
        moldura = {1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25}
        e["moldura"] = sum(1 for x in s if x in moldura)
    if m.chave == "megasena":
        e["ate_31"] = sum(1 for x in s if x <= 31)  # "datas": muito jogadas, prêmio dividido
    return e


def percentil(valor: float, amostra: list[float]) -> float:
    if not amostra:
        return float("nan")
    abaixo = sum(1 for v in amostra if v < valor)
    iguais = sum(1 for v in amostra if v == valor)
    return 100.0 * (abaixo + 0.5 * iguais) / len(amostra)


def backtest(m: Modalidade, jogos: list[list[int]], sorteios) -> dict:
    res = []
    for i, j in enumerate(jogos, start=1):
        hist = [acertos(j, d) for _, d in sorteios]
        faixas = {k: sum(1 for h in hist if h == k) for k in m.faixas}
        esperado = {k: p * len(sorteios) for k, p in prob_faixas(m, len(j)).items()}
        media_esp = len(j) * m.sorteadas / m.universo
        var = (len(j) * m.sorteadas * (m.universo - len(j)) * (m.universo - m.sorteadas)
               / (m.universo ** 2 * (m.universo - 1)))
        media = statistics.fmean(hist) if hist else 0.0
        z = (media - media_esp) / ((var / len(hist)) ** 0.5) if hist and var > 0 else 0.0
        res.append({"jogo": i, "media_acertos": round(media, 4), "media_esperada": round(media_esp, 4),
                    "z_media": round(z, 2), "premios_por_faixa": faixas,
                    "premios_esperados": {k: round(v, 2) for k, v in esperado.items()},
                    "premios_total": sum(faixas.values()),
                    "premios_total_esperado": round(sum(esperado.values()), 2)})
    return {"concursos": len(sorteios), "jogos": res}


def metrica_carteira(m, jogos, sorteios) -> int:
    """Concursos em que pelo menos um jogo premiou."""
    sets = [set(j) for j in jogos]
    return sum(1 for _, d in sorteios
               if any(len(s & set(d)) in m.faixas for s in sets))


def controle_aleatorio(m, jogos, sorteios, n_ctrl: int, rng: random.Random) -> dict:
    real = metrica_carteira(m, jogos, sorteios)
    tamanhos = [len(j) for j in jogos]
    dez = list(m.dezenas())
    amostra = [metrica_carteira(m, [rng.sample(dez, t) for t in tamanhos], sorteios)
               for _ in range(n_ctrl)]
    p_valor = (1 + sum(1 for v in amostra if v >= real)) / (1 + n_ctrl)
    return {"metrica": "concursos com >=1 jogo premiado", "carteira": real,
            "controle_media": round(statistics.fmean(amostra), 2),
            "controle_p5": sorted(amostra)[int(0.05 * n_ctrl)],
            "controle_p95": sorted(amostra)[int(0.95 * n_ctrl) - 1],
            "percentil": round(percentil(real, amostra), 1), "p_valor_unilateral": round(p_valor, 4),
            "n_controles": n_ctrl}


def redundancia(m: Modalidade, jogos: list[list[int]]) -> dict:
    pares = []
    for (i, a), (j, b) in combinations(enumerate(jogos, start=1), 2):
        ov = acertos(a, b)
        esp = len(a) * len(b) / m.universo  # sobreposição esperada entre dois jogos aleatórios
        pares.append({"a": i, "b": j, "sobreposicao": ov, "esperado": round(esp, 2)})
    expo = {d: 0 for d in m.dezenas()}
    for j in jogos:
        for d in set(j):
            if d in expo:  # fora da faixa já foi reportado na validação
                expo[d] += 1
    n = len(jogos)
    ausentes = [d for d, c in expo.items() if c == 0]
    sempre = [d for d, c in expo.items() if c == n and n > 1]
    return {"pares": pares, "exposicao": expo, "ausentes": ausentes, "em_todos": sempre}


def limite_redundante(m: Modalidade, a: int, b: int) -> int:
    """Sobreposição a partir da qual o par é sinalizado: média + 2 desvios da
    hipergeométrica entre dois jogos aleatórios (arredondado para cima)."""
    N = m.universo
    mu = a * b / N
    sd = (a * b * (N - a) * (N - b) / (N * N * (N - 1))) ** 0.5
    return int(mu + 2 * sd) + 1


def sugerir_trocas(m: Modalidade, jogos, red) -> list[str]:
    """Para cada par redundante, sugere trocar no 2º jogo uma dezena compartilhada
    pela dezena menos exposta da carteira (reduz sobreposição, não muda a chance
    individual do jogo — todas as combinações são equiprováveis)."""
    expo = dict(red["exposicao"])
    sug = []
    for p in red["pares"]:
        a, b = jogos[p["a"] - 1], jogos[p["b"] - 1]
        if p["sobreposicao"] < limite_redundante(m, len(a), len(b)):
            continue
        comum = sorted(set(a) & set(b), key=lambda d: (-expo[d], d))
        livres = sorted((d for d in m.dezenas() if d not in a and d not in b), key=lambda d: (expo[d], d))
        if comum and livres:
            sai, entra = comum[0], livres[0]
            expo[sai] -= 1
            expo[entra] += 1
            sug.append(f"Jogos {p['a']} e {p['b']} dividem {p['sobreposicao']} dezenas "
                       f"(esperado {p['esperado']}). No jogo {p['b']}: trocar {sai:02d} por {entra:02d} "
                       f"(a {sai:02d} está em {red['exposicao'][sai]} jogos; a {entra:02d} em "
                       f"{red['exposicao'][entra]}).")
    return sug


# ---------------------------------------------------------- alegações ---


def checar_alegacoes(m, jogos, sorteios_por_conc, alegacoes) -> list[dict]:
    """Alegações vindas de fora (outro script, planilha, conversa).
    Formatos aceitos por item:
      {"jogo": 3, "concurso": 3500, "acertos": 13}
      {"jogo": 3, "soma": 201} | {"jogo": 3, "pares": 7}
      {"jogos": [1, 2], "sobreposicao": 11}
      {"jogo": 3, "valido": true}"""
    saida = []
    for al in alegacoes:
        r = dict(al)
        try:
            if "sobreposicao" in al:
                a, b = al["jogos"]
                r["real"] = acertos(jogos[a - 1], jogos[b - 1])
                r["afirmado"] = al["sobreposicao"]
            elif "acertos" in al:
                d = sorteios_por_conc.get(al["concurso"])
                if d is None:
                    r["erro"] = f"concurso {al['concurso']} não está no histórico"
                    saida.append(r)
                    continue
                r["real"] = acertos(jogos[al["jogo"] - 1], d)
                r["afirmado"] = al["acertos"]
            elif "valido" in al:
                j = jogos[al["jogo"] - 1]
                r["real"] = (m.min_aposta <= len(j) <= m.max_aposta and len(set(j)) == len(j)
                             and all(m.menor <= x <= m.maior for x in j))
                r["afirmado"] = bool(al["valido"])
            else:
                chave = next(k for k in ("soma", "pares") if k in al)
                r["real"] = estrutura(m, jogos[al["jogo"] - 1])[chave]
                r["afirmado"] = al[chave]
        except (IndexError, KeyError, StopIteration, TypeError, ValueError) as exc:
            r["erro"] = f"alegação malformada: {exc}"
            saida.append(r)
            continue
        r["confere"] = r["real"] == r["afirmado"]
        saida.append(r)
    return saida


# ----------------------------------------------------------------- Lean ---


def nucleo_lean() -> str:
    fonte = (Path(__file__).resolve().parent.parent / "lean" / "Loterias.lean").read_text(encoding="utf-8")
    ini = fonte.index("-- BEGIN-NUCLEO")
    fim = fonte.index("-- END-NUCLEO") + len("-- END-NUCLEO")
    return fonte[ini:fim]


def lista_lean(xs) -> str:
    return "[" + ", ".join(str(x) for x in xs) + "]"


def gerar_lean(m, jogos, sorteios_usados, alegacoes_chk, red, validos_flags) -> tuple[str, dict[str, str]]:
    """Gera Verificacao.lean. Devolve (texto, {nome_teorema: descrição})."""
    linhas = ["/- Gerado por verificar_palpites.py. Rodar: lean Verificacao.lean",
              "   Compilou sem erro => todas as alegações abaixo estão provadas.",
              "   Erro num teorema => aquela alegação é falsa (ver relatorio.md). -/",
              "set_option maxRecDepth 20000", "", nucleo_lean(), "", "open Loterias", ""]
    teoremas: dict[str, str] = {}

    def teorema(nome, enunciado, desc):
        teoremas[nome] = desc
        linhas.append(f"theorem {nome} : {enunciado} := by decide")

    t = sorted({len(j) for j in jogos if m.min_aposta <= len(j) <= m.max_aposta})
    linhas.append("-- Probabilidades exatas por tamanho de jogo (numeradores; denominador = totalSorteios)")
    teorema(f"total_{m.lean}", f"totalSorteios {m.lean} = {total(m)}", "total de sorteios possíveis")
    for tam in t:
        teorema(f"premio_t{tam}", f"favoraveisPremio {m.lean} {tam} = {sum(favoraveis(m, tam, k) for k in m.faixas)}",
                f"sorteios que premiam um jogo de {tam} dezenas")
    linhas.append("")
    for i, j in enumerate(jogos, start=1):
        linhas.append(f"def jogo{i} : List Nat := {lista_lean(j)}")
        teorema(f"jogo{i}_valido", f"apostaValida {m.lean} jogo{i} = {'true' if validos_flags[i - 1] else 'false'}",
                f"jogo {i} {'válido' if validos_flags[i - 1] else 'inválido'}")
        e = estrutura(m, j)
        teorema(f"jogo{i}_soma", f"soma jogo{i} = {e['soma']}", f"soma do jogo {i} = {e['soma']}")
        teorema(f"jogo{i}_pares", f"pares jogo{i} = {e['pares']}", f"pares do jogo {i} = {e['pares']}")
    linhas.append("")
    for conc, d in sorteios_usados:
        linhas.append(f"def c{conc} : List Nat := {lista_lean(d)}")
        for i, j in enumerate(jogos, start=1):
            teorema(f"jogo{i}_c{conc}", f"acertos jogo{i} c{conc} = {acertos(j, d)}",
                    f"jogo {i} no concurso {conc}: {acertos(j, d)} acertos")
    linhas.append("")
    for p in red["pares"]:
        teorema(f"sobrep_{p['a']}_{p['b']}", f"acertos jogo{p['a']} jogo{p['b']} = {p['sobreposicao']}",
                f"jogos {p['a']} e {p['b']} dividem {p['sobreposicao']}")
    if alegacoes_chk:
        linhas += ["", "-- Alegações externas: escritas com o valor AFIRMADO (falsas não compilam)"]
        for n, al in enumerate(alegacoes_chk, start=1):
            if "erro" in al:
                continue
            if "sobreposicao" in al:
                a, b = al["jogos"]
                enun = f"acertos jogo{a} jogo{b} = {al['afirmado']}"
            elif "acertos" in al:
                c = al["concurso"]
                if f"def c{c} :" not in "\n".join(linhas):
                    linhas.append(f"def c{c} : List Nat := {lista_lean(al['_sorteio'])}")
                enun = f"acertos jogo{al['jogo']} c{c} = {al['afirmado']}"
            elif "valido" in al:
                enun = f"apostaValida {m.lean} jogo{al['jogo']} = {'true' if al['afirmado'] else 'false'}"
            else:
                chave = "soma" if "soma" in al else "pares"
                enun = f"{chave} jogo{al['jogo']} = {al['afirmado']}"
            teorema(f"alegacao{n}", enun, f"alegação externa {n}: {json.dumps({k: v for k, v in al.items() if not k.startswith('_')}, ensure_ascii=False)}")
    return "\n".join(linhas) + "\n", teoremas


def rodar_lean(arquivo: Path, teoremas: dict[str, str]) -> dict:
    lean = shutil.which("lean")
    if lean is None:
        return {"status": "lean não instalado", "falhas": []}
    proc = subprocess.run([lean, str(arquivo)], capture_output=True, text=True, timeout=1800)
    texto = proc.stdout + proc.stderr
    linhas_fonte = arquivo.read_text(encoding="utf-8").splitlines()
    falhas = []
    for mt in re.finditer(r":(\d+):\d+: error", texto):
        n = int(mt.group(1))
        for k in range(n - 1, -1, -1):
            mm = re.match(r"theorem (\w+)", linhas_fonte[k]) if k < len(linhas_fonte) else None
            if mm:
                falhas.append({"teorema": mm.group(1), "descricao": teoremas.get(mm.group(1), "")})
                break
    return {"status": "ok" if proc.returncode == 0 else "falhou", "falhas": falhas,
            "saida": texto[-4000:]}


# ------------------------------------------------------------ relatório ---


def fmt_prob(p: float) -> str:
    return "0" if p == 0 else f"1 em {1 / p:,.0f}".replace(",", ".")


def relatorio(m, jogos, probs, bt, ctrl, red, est, est_hist, sug, alegs, lean_res, avisos) -> str:
    L = [f"# Verificação de palpites — {m.nome}", ""]
    L.append(f"{len(jogos)} jogo(s). Universo {m.menor:02d}–{m.maior:02d}, {m.sorteadas} sorteadas, "
             f"faixas premiadas: {', '.join(map(str, m.faixas))} acertos.")
    L.append("")
    L.append("> Todas as combinações têm a mesma probabilidade em cada sorteio. Nada aqui aumenta "
             "a chance de um jogo; o que dá para melhorar é erro, redundância, custo e divisão de prêmio.")
    L += ["", "## 1. Validação"]
    if not probs:
        L.append("Nenhum problema de formato.")
    for p in probs:
        L.append(f"- Jogo {p.jogo} — **{p.tipo}**: {p.detalhe}" + (" (corrigido em jogos_corrigidos.txt)" if p.corrigivel else ""))
    L += ["", "## 2. Probabilidade exata por jogo (hipergeométrica)", "",
          "| Jogo | Dezenas | Apostas simples equiv. | " + " | ".join(f"{k} ac." for k in m.faixas) + " | Algum prêmio |",
          "|---|---|---|" + "---|" * len(m.faixas) + "---|"]
    for i, j in enumerate(jogos, start=1):
        if not (m.min_aposta <= len(set(j)) <= m.max_aposta):
            continue
        pf = prob_faixas(m, len(set(j)))
        L.append(f"| {i} | {len(set(j))} | {apostas_simples(m, len(set(j)))} | "
                 + " | ".join(fmt_prob(pf[k]) for k in m.faixas) + f" | {fmt_prob(prob_premio(m, len(set(j))))} |")
    if m.chave == "lotomania":
        L.append("\nNa Lotomania 20 e 0 acertos têm exatamente a mesma chance (provado em Lean: `simetria_lotomania`).")
    if bt:
        L += ["", f"## 3. Backtest em {bt['concursos']} concursos", "",
              "| Jogo | Média acertos | Esperada | z | Prêmios | Esperados |", "|---|---|---|---|---|---|"]
        for r in bt["jogos"]:
            L.append(f"| {r['jogo']} | {r['media_acertos']} | {r['media_esperada']} | {r['z_media']} | "
                     f"{r['premios_total']} | {r['premios_total_esperado']} |")
        k = len(bt["jogos"])
        L.append(f"\n|z| ≥ {2.0 if k == 1 else round(_z_bonf(k), 2)} seria o limite de significância com "
                 f"{k} jogos (Bonferroni, 5%). Abaixo disso a diferença é ruído.")
    if ctrl:
        L += ["", "## 4. Controle aleatório (mesmos tamanhos de jogo)", "",
              f"Concursos com ≥1 jogo premiado: carteira **{ctrl['carteira']}**, carteiras aleatórias "
              f"média {ctrl['controle_media']} (p5 {ctrl['controle_p5']}, p95 {ctrl['controle_p95']}). "
              f"Percentil {ctrl['percentil']}, p-valor unilateral {ctrl['p_valor_unilateral']} "
              f"({ctrl['n_controles']} controles).",
              "",
              ("**Supera o acaso com significância.** Desconfie mesmo assim: os jogos foram montados olhando "
               "este histórico? Se sim, é sobreajuste — repita só com concursos posteriores à montagem."
               if ctrl["p_valor_unilateral"] < 0.05 else
               "Não supera o acaso: o desempenho histórico está dentro do que jogos aleatórios fazem.")]
    L += ["", "## 5. Redundância e cobertura", ""]
    flag = [p for p in red["pares"] if p["sobreposicao"] >= limite_redundante(m, len(jogos[p["a"] - 1]), len(jogos[p["b"] - 1]))]
    L.append(f"Pares com sobreposição acima de média+2dp: {len(flag)} de {len(red['pares'])}.")
    for p in flag[:30]:
        L.append(f"- Jogos {p['a']} e {p['b']}: {p['sobreposicao']} em comum (esperado {p['esperado']})")
    L.append(f"\nDezenas fora de todos os jogos ({len(red['ausentes'])}): "
             + (", ".join(f"{d:02d}" for d in red["ausentes"]) or "nenhuma"))
    if red["em_todos"]:
        L.append(f"Dezenas em todos os jogos ({len(red['em_todos'])}): " + ", ".join(f"{d:02d}" for d in red["em_todos"])
                 + " — se uma delas não sair, todos os jogos perdem juntos.")
    L += ["", "## 6. Estrutura (comparada ao histórico)", ""]
    chaves = list(est[0].keys()) if est else []
    L.append("| Jogo | " + " | ".join(chaves) + " |")
    L.append("|---|" + "---|" * len(chaves))
    for i, e in enumerate(est, start=1):
        cel = []
        comparavel = est_hist and len(jogos[i - 1]) == m.sorteadas
        for c in chaves:
            pc = percentil(e[c], est_hist.get(c, [])) if comparavel else None
            marca = " ⚠" if pc is not None and (pc < 2.5 or pc > 97.5) else ""
            cel.append(f"{e[c]} (p{pc:.0f}){marca}" if pc is not None else f"{e[c]}")
        L.append(f"| {i} | " + " | ".join(cel) + " |")
    if est_hist:
        L.append("\n⚠ = fora do intervalo central de 95% dos sorteios (só comparável para jogos com o mesmo "
                 "número de dezenas do sorteio). Estrutura rara não reduz a chance do jogo — "
                 "cada combinação é equiprovável —, mas também não a aumenta.")
    if m.chave == "megasena":
        L.append("\nMega-Sena: jogos com muitas dezenas ≤ 31 (datas) não têm menos chance, mas dividem o "
                 "prêmio com mais apostadores quando acertam.")
    L += ["", "## 7. Onde melhorar", ""]
    itens = []
    if any(p.tipo in ("faixa", "tamanho") for p in probs):
        itens.append("Corrigir os jogos inválidos (seção 1): eles não seriam aceitos na lotérica.")
    if any(p.tipo == "duplicado" for p in probs):
        itens.append("Remover jogos duplicados: pagam duas vezes pelo mesmo resultado.")
    itens += sug
    if red["ausentes"] and len(jogos) > 1:
        itens.append(f"{len(red['ausentes'])} dezenas não aparecem em nenhum jogo. Se a carteira busca "
                     "cobertura, use-as nas trocas acima.")
    if ctrl and ctrl["p_valor_unilateral"] >= 0.05:
        itens.append("O método não mostrou vantagem sobre o acaso no histórico: escolha a carteira por custo, "
                     "cobertura e baixa redundância, não pela previsão.")
    L += [f"{n}. {t}" for n, t in enumerate(itens, start=1)] or ["Nada a corrigir."]
    if alegs:
        L += ["", "## 8. Alegações externas conferidas", ""]
        for a in alegs:
            if "erro" in a:
                L.append(f"- ❓ {a}: {a['erro']}")
            else:
                L.append(f"- {'✅' if a['confere'] else '❌'} afirmado {a['afirmado']}, real {a['real']} — "
                         + json.dumps({k: v for k, v in a.items() if k not in ('real', 'confere', 'afirmado') and not k.startswith('_')},
                                      ensure_ascii=False))
    L += ["", "## Certificado Lean 4", ""]
    if lean_res is None:
        L.append("Gerado em `Verificacao.lean`, não executado. Rode `lean Verificacao.lean` "
                 "(sem erros = todas as contas acima estão provadas).")
    else:
        L.append(f"Status: **{lean_res['status']}**.")
        for f in lean_res["falhas"]:
            L.append(f"- ❌ `{f['teorema']}`: {f['descricao']}")
    if avisos:
        L += ["", "## Avisos de leitura", ""] + [f"- {a}" for a in avisos[:50]]
    return "\n".join(L) + "\n"


def _z_bonf(k: int) -> float:
    """Quantil normal bicaudal para alfa=0,05/k (bisseção, sem scipy)."""
    from math import erfc, sqrt  # noqa: PLC0415

    alvo = 0.05 / k
    lo, hi = 0.0, 10.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if erfc(mid / sqrt(2)) > alvo:
            lo = mid
        else:
            hi = mid
    return hi


# ------------------------------------------------------------------ main ---


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modalidade", help="lotofacil | lotomania | megasena (obrigatório; pergunta se omitido)")
    ap.add_argument("--jogos", required=True, type=Path)
    ap.add_argument("--historico", type=Path)
    ap.add_argument("--alegacoes", type=Path)
    ap.add_argument("--saida", type=Path, default=Path("verificacao"))
    ap.add_argument("--controles", type=int, default=2000)
    ap.add_argument("--semente", type=int, default=42)
    ap.add_argument("--concursos-lean", type=int, default=5,
                    help="quantos concursos mais recentes entram no certificado Lean")
    ap.add_argument("--rodar-lean", action="store_true")
    a = ap.parse_args(argv)

    m = resolver_modalidade(a.modalidade)
    jogos_brutos = ler_jogos(a.jogos)
    if not jogos_brutos:
        sys.exit("ERRO: nenhum jogo lido.")
    probs, corrigidos = validar(m, jogos_brutos)
    # análises usam a versão sem repetição; jogos sem correção segura ficam de fora
    jogos = [sorted(set(x for x in j if m.menor <= x <= m.maior)) for j in jogos_brutos]
    validos = [m.min_aposta <= len(set(j)) <= m.max_aposta and len(set(j)) == len(j)
               and all(m.menor <= x <= m.maior for x in j) for j in jogos_brutos]

    sorteios, avisos = ([], [])
    if a.historico:
        sorteios, avisos = ler_historico(a.historico, m)
        if not sorteios:
            sys.exit("ERRO: nenhum sorteio válido no histórico. Avisos:\n" + "\n".join(avisos[:20]))
    por_conc = {c: d for c, d in sorteios}

    analisaveis = [j for j in jogos if m.min_aposta <= len(j) <= m.max_aposta]
    bt = backtest(m, jogos, sorteios) if sorteios else None
    ctrl = (controle_aleatorio(m, analisaveis, sorteios, a.controles, random.Random(a.semente))
            if sorteios and analisaveis and a.controles > 0 else None)
    red = redundancia(m, jogos)
    est = [estrutura(m, j) for j in jogos]
    est_hist: dict[str, list] = {}
    if sorteios:
        for _, d in sorteios:
            for k, v in estrutura(m, d).items():
                est_hist.setdefault(k, []).append(v)
    sug = sugerir_trocas(m, jogos, red)

    alegs = []
    if a.alegacoes:
        alegs = checar_alegacoes(m, jogos_brutos, por_conc, json.loads(a.alegacoes.read_text(encoding="utf-8")))
        for al in alegs:
            if "concurso" in al and al.get("concurso") in por_conc:
                al["_sorteio"] = por_conc[al["concurso"]]

    a.saida.mkdir(parents=True, exist_ok=True)
    usados = sorteios[-a.concursos_lean:] if sorteios else []
    texto_lean, teoremas = gerar_lean(m, jogos_brutos, usados, alegs, redundancia(m, jogos_brutos), validos)
    arq_lean = a.saida / "Verificacao.lean"
    arq_lean.write_text(texto_lean, encoding="utf-8")
    lean_res = rodar_lean(arq_lean, teoremas) if a.rodar_lean else None

    if any(p.corrigivel for p in probs):
        linhas = [" ".join(f"{x:02d}" for x in c) for c in corrigidos if c is not None]
        (a.saida / "jogos_corrigidos.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")

    (a.saida / "relatorio.md").write_text(
        relatorio(m, jogos, probs, bt, ctrl, red, est, est_hist, sug, alegs, lean_res, avisos), encoding="utf-8")
    (a.saida / "resultado.json").write_text(json.dumps({
        "modalidade": m.chave, "jogos": jogos_brutos, "problemas": [p.__dict__ for p in probs],
        "probabilidades": {str(len(j)): {str(k): v for k, v in prob_faixas(m, len(j)).items()} for j in analisaveis},
        "backtest": bt, "controle": ctrl,
        "redundancia": {**red, "exposicao": {str(k): v for k, v in red["exposicao"].items()}},
        "estrutura": est, "sugestoes": sug,
        "alegacoes": [{k: v for k, v in al.items() if not k.startswith("_")} for al in alegs],
        "lean": lean_res, "avisos": avisos}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{m.nome}: {len(jogos_brutos)} jogos, {len(probs)} problema(s), {len(sorteios)} concursos.")
    print(f"Relatório: {a.saida / 'relatorio.md'}")
    print(f"Certificado Lean: {arq_lean} ({len(teoremas)} teoremas)")
    if lean_res:
        print(f"Lean: {lean_res['status']} ({len(lean_res['falhas'])} falha(s))")
    falsas = [x for x in alegs if x.get("confere") is False]
    if falsas:
        print(f"ATENÇÃO: {len(falsas)} alegação(ões) externa(s) não conferem.")
    return 1 if (falsas or (lean_res and lean_res["status"] == "falhou")) else 0


if __name__ == "__main__":
    sys.exit(main())
