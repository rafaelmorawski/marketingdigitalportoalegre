# -*- coding: utf-8 -*-
"""Regressão dos métodos de movimentação: nenhuma projeção pode usar o sorteio que ela projeta (nem os seguintes)."""
import os, sys, unittest
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(RAIZ, "lab"))
from dados import carregar_historico
from movimento import METODOS, projecoes, sintetico, ordem

class SemVazamento(unittest.TestCase):
    def test_futuro_trocado_nao_muda_a_projecao(self):
        D = carregar_historico()["D"].astype(np.int8)
        for t in (600, len(D) - 1):
            D2 = D.copy(); D2[t:] = sintetico(len(D) - t, np.random.default_rng(99))
            a = dict(projecoes(D[: t + 1], t0=t, seed=5))[t]; b = dict(projecoes(D2[: t + 1], t0=t, seed=5))[t]
            for m in METODOS: self.assertTrue(np.array_equal(a[m], b[m]), f"{m} usa o futuro em t={t}")

    def test_desempate_aleatorio(self):
        # nota constante: o top-20 não pode ser sempre 00–19 (regra nº 1 da seção 11 do CLAUDE.md)
        rng = np.random.default_rng(1); tops = [set(ordem(np.zeros(100), rng)[:20].tolist()) for _ in range(30)]
        self.assertLess(np.mean([len(t & set(range(20))) for t in tops]), 8)

if __name__ == "__main__":
    unittest.main()
