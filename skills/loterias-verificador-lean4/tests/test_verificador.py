"""Testes: python3 -m pytest tests/ (ou python3 tests/test_verificador.py)."""
import json
import random
import subprocess
import sys
import tempfile
from math import comb
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import verificar_palpites as vp  # noqa: E402


def choose_lean(n, k):
    """Espelho exato do `choose` do Loterias.lean (fórmula multiplicativa com /)."""
    acc = 1
    for i in range(k):
        acc = acc * max(n - i, 0) // (i + 1)
    return acc


def fav_lean(m, t, k):
    return choose_lean(t, k) * choose_lean(max(m.universo - t, 0), m.sorteadas - k) if k <= m.sorteadas else 0


def test_choose_lean_igual_math_comb():
    for n in range(0, 101):
        for k in range(0, 25):
            assert choose_lean(n, k) == comb(n, k), (n, k)


def test_teoremas_fixos_do_Loterias_lean():
    M = vp.MODALIDADES
    assert choose_lean(25, 15) == 3268760
    assert choose_lean(60, 6) == 50063860
    assert choose_lean(100, 20) == 535983370403809682970
    for m, t in ((M["lotofacil"], 15), (M["megasena"], 6), (M["lotomania"], 50)):
        tot = choose_lean(m.universo, m.sorteadas)
        assert sum(fav_lean(m, t, k) for k in range(m.sorteadas + 1)) == tot
        assert sum(k * fav_lean(m, t, k) for k in range(m.sorteadas + 1)) * m.universo == t * m.sorteadas * tot
    assert fav_lean(M["lotofacil"], 15, 15) == 1 and fav_lean(M["megasena"], 6, 6) == 1
    assert fav_lean(M["lotomania"], 50, 20) == fav_lean(M["lotomania"], 50, 0)


def _cenario(tmp, chave, jogos, n_conc=300, alegacoes=None, semente=1):
    m = vp.MODALIDADES[chave]
    rng = random.Random(semente)
    hist = tmp / "hist.csv"
    with hist.open("w") as f:
        f.write("Concurso;Data;" + ";".join(f"Bola{i}" for i in range(1, m.sorteadas + 1)) + "\n")
        for c in range(1, n_conc + 1):
            f.write(f"{c};01/01/2020;" + ";".join(map(str, rng.sample(list(m.dezenas()), m.sorteadas))) + "\n")
    (tmp / "jogos.txt").write_text("\n".join(" ".join(map(str, j)) for j in jogos) + "\n")
    args = ["--modalidade", chave, "--jogos", str(tmp / "jogos.txt"), "--historico", str(hist),
            "--saida", str(tmp / "out"), "--controles", "300"]
    if alegacoes is not None:
        (tmp / "al.json").write_text(json.dumps(alegacoes))
        args += ["--alegacoes", str(tmp / "al.json")]
    rc = vp.main(args)
    return rc, json.loads((tmp / "out" / "resultado.json").read_text()), (tmp / "out")


def test_lotofacil_erros_plantados_e_alegacao_falsa():
    j1 = list(range(1, 16))
    j_rep = list(range(1, 15)) + [14, 20]        # 16 números com 14 repetido -> 15 distintos
    j_fora = list(range(1, 15)) + [26]           # 26 fora da faixa
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        rc, r, out = _cenario(tmp, "lotofacil", [j1, j1, j_rep, j_fora],
                              alegacoes=[{"jogo": 1, "soma": 120}, {"jogo": 1, "soma": 999},
                                         {"jogos": [1, 2], "sobreposicao": 15},
                                         {"jogo": 1, "concurso": 300, "acertos": 99}])
        tipos = {(p["jogo"], p["tipo"]) for p in r["problemas"]}
        assert (2, "duplicado") in tipos and (3, "repetição") in tipos and (4, "faixa") in tipos
        conf = [a.get("confere") for a in r["alegacoes"]]
        assert conf == [True, False, True, False]
        assert rc == 1                                   # alegação falsa -> código de saída 1
        lean = (out / "Verificacao.lean").read_text()
        assert "theorem jogo4_valido : apostaValida lotofacil jogo4 = false" in lean
        assert "theorem alegacao2 : soma jogo1 = 999" in lean   # falsa: Lean deve recusar
        assert (out / "jogos_corrigidos.txt").exists()
        rel = (out / "relatorio.md").read_text()
        assert "## 7. Onde melhorar" in rel and "duplicado" in rel


def test_megasena_redundancia_e_sugestao():
    with tempfile.TemporaryDirectory() as d:
        rc, r, out = _cenario(Path(d), "megasena", [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 7], [10, 20, 30, 40, 50, 60, 33]])
        assert rc == 0 and not r["problemas"]
        assert any("Jogos 1 e 2" in s for s in r["sugestoes"])
        assert abs(r["probabilidades"]["6"]["6"] - 1 / 50063860) < 1e-15


def test_lotomania_zero_e_tamanho():
    rng = random.Random(3)
    jogos = [rng.sample(range(100), 50), rng.sample(range(100), 49)]
    with tempfile.TemporaryDirectory() as d:
        rc, r, out = _cenario(Path(d), "lotomania", jogos)
        assert (2, "tamanho") in {(p["jogo"], p["tipo"]) for p in r["problemas"]}
        p = r["probabilidades"]["50"]
        assert p["20"] == p["0"]


def test_sem_modalidade_nao_supoe():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "j.txt").write_text("1 2 3 4 5 6\n")
        proc = subprocess.run([sys.executable, str(RAIZ / "scripts" / "verificar_palpites.py"),
                               "--jogos", str(Path(d) / "j.txt")], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL)
        assert proc.returncode != 0 and "--modalidade" in proc.stderr


if __name__ == "__main__":
    for nome, f in list(globals().items()):
        if nome.startswith("test_"):
            f()
            print("ok", nome)
