# Pré-registro — movimentação sorteio a sorteio e projeção do próximo (04/12/2026)

Pedido do Rafael: observar, do C1 até hoje, como os sorteios "se movem" de um para o outro (rotação, aparições, ritmo) e montar
a partir disso a aparição do próximo sorteio, como teste, chegando ao último sorteio (C3006) e projetando o próximo (C3007).

Dados: C1–C3006 (planilha da Caixa de 02/12/2026; C1–C2988 conferidos com a API, 0 divergências).
Regra de desempate em todo ranking: ALEATÓRIA (CLAUDE.md, seção 11, erro nº 1).

## Família A — a movimentação existe além do acaso? (nulo: 200 históricos uniformes de 3.006 sorteios; p empírico)
- A1 Rotação numérica: para cada deslocamento k = 1..99, quantas dezenas de t são (dezena de t−1) + k (mod 100). Esperado 4 por par de sorteios. χ² sobre os 99 deslocamentos.
- A2 Rotação no volante (10×10, com volta): deslocamentos (linhas, colunas) ≠ (0,0), 99 deslocamentos. χ².
- A3 Transição dezena → dezena (matriz 100×100 de t−1 para t). χ².
- A4 Ritmo: chance de sair dado o atraso g (g = 0..29 e 30+). χ² de "taxa constante".
- A5 Ritmo: correlação entre atrasos consecutivos da mesma dezena (Spearman agregado).
- A6 Pares: dispersão das contagens dos 4.950 pares de dezenas que saem juntas (índice variância/média).

## Família B — métodos de projeção (walk-forward C501–C3006: cada projeção usa só sorteios anteriores)
Cada método dá uma nota às 100 dezenas; a projeção são as 20 de maior nota (top-20) e o bilhete as 50 de maior nota (top-50).
- B1 Análogos-1: os 50 sorteios do passado mais parecidos com o último (dezenas em comum); nota = quantas vezes cada dezena saiu no sorteio SEGUINTE a eles.
- B2 Análogos-3: idem, comparando os 3 últimos sorteios alinhados.
- B3 Markov empírico: nota = soma, sobre as dezenas do último sorteio, do "lift" observado (quanto cada dezena saiu depois delas, acima de 20%).
- B4 Rotação: o deslocamento k mais frequente até agora; projeção = último sorteio deslocado de k.
- B5 Ritmo: nota = taxa histórica de sair com o atraso atual da dezena ("chegou a hora").
- B6 Conjunto: média dos postos de B1–B5.
Métricas: acertos do top-20 (esperado 4,00; dp 1,64) e do top-50 (esperado 10,00; dp 2,01); z = (média − esperado)/(dp/√n).

## Decisão
Total de 6 + 12 = 18 testes → Bonferroni p < 0,0028 (|z| > 2,99). Um teste só "passa" se cruzar o limiar E replicar nas duas metades (C501–C1753 e C1754–C3006) com o mesmo sinal.
Calibração: os métodos B rodam também num histórico uniforme sintético (deve dar ≈ 4,00 e 10,00).
Projeção do C3007: cada método B gera top-20 e top-50 com dados até o C3006, gravados em `data/projecoes_previsoes.json` antes do sorteio; o `lab/robo.py` confere e acumula em `data/projecoes_forward.csv` (regra: 100 sorteios novos, z ≥ 2,99 e replicação 50+50).

## Resultado (rodado em 04/12/2026, `python3 lab/movimento.py 200`; nulo com 200 históricos uniformes)
**Nenhum dos 18 testes passou (p < 0,0028 / |z| > 2,99). Sem sinal.**

| Família A | real | média do nulo | p |
|---|---|---|---|
| A1 rotação numérica (99 deslocamentos) | 56,9 | 63,6 | 0,45 |
| A2 rotação no volante (99 deslocamentos) | 57,1 | 63,6 | 0,44 |
| A3 transição dezena→dezena (100×100) | 6.422 | 6.415 | 0,94 |
| A4 ritmo: taxa por atraso (0–29, 30+) | 33,2 | 30,1 | 0,66 |
| A5 ritmo: atrasos seguidos (Spearman) | +0,0065 | +0,0002 | 0,16 |
| A6 pares: dispersão dos 4.950 pares | 0,9680 | 0,9679 | 0,995 |
Deslocamento mais desviado: +91 (z +2,18; o maior de 99 deve ficar perto de 2,5–3 por acaso). Taxa de sair com atraso 0, 1, 2, 5, 10, 20, 30+: 20,06%, 19,76%, 19,90%, 19,99%, 19,99%, 20,09%, 16,79% (poucos casos em 30+).

| Família B (C501–C3006, n = 2.506) | top-20 (esp. 4,00) | z | top-50 (esp. 10,00) | z | C2989–C3006 |
|---|---|---|---|---|---|
| B1 análogos-1 | 3,946 | −1,68 | 10,019 | +0,48 | 3,72 / 10,28 |
| B2 análogos-3 | 3,967 | −1,03 | 9,992 | −0,21 | 3,83 / 9,56 |
| B3 markov | 4,015 | +0,47 | 9,984 | −0,41 | 4,11 / 9,67 |
| B4 rotação | 4,011 | +0,35 | 9,990 | −0,26 | 4,17 / 9,78 |
| B5 ritmo | 3,987 | −0,41 | 9,993 | −0,18 | 3,78 / 9,39 |
| B6 conjunto | 4,001 | +0,04 | 9,985 | −0,37 | 3,44 / 9,72 |
Calibração num histórico uniforme sintético: 3,98–4,06 e 9,95–10,05 (os métodos não têm defeito que crie ou destrua acerto). Teste de vazamento: trocar o futuro não muda nenhuma projeção (`tests/test_movimento.py`).

Projeções do C3007 registradas em `data/projecoes_previsoes.json` às 08:31:59 UTC de 04/12/2026 (antes do sorteio das 20h), com dados até o C3006; serão conferidas pelo `lab/robo.py`.
