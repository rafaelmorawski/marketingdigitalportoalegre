---
name: loterias-verificador-lean4
description: Use when o usuário pedir para verificar, conferir, validar, corrigir ou diagnosticar palpites/jogos/carteira de Lotofácil, Lotomania ou Mega-Sena; quando perguntar "onde posso melhorar meus jogos?", "esses jogos estão certos?", "quantos pontos fiz?", "meu método bate o acaso?"; ao conferir números vindos de outra fonte (planilha, script, AlphaProof, outra IA); ou quando pedir prova formal, Lean, Lean 4, teorema ou certificado sobre jogos de loteria.
---

# Verificador de palpites com certificado Lean 4

Três camadas: **validar** (o jogo é aceito?), **medir** (probabilidade exata, backtest,
controle aleatório, redundância) e **provar** (cada número afirmado vira teorema Lean 4
provado por `decide`; afirmação falsa não compila).

Princípio: todas as combinações são equiprováveis. O que dá para melhorar é erro de
formato, redundância entre jogos, custo, cobertura e divisão de prêmio. O verificador
nunca promete aumentar a chance de acerto de um jogo.

## Passo 0 — perguntar a modalidade (sempre, antes de rodar)

Se a mensagem do usuário não nomeia a modalidade com todas as letras, pergunte com
`AskUserQuestion` antes de qualquer cálculo:

- pergunta: "Qual modalidade vamos analisar?"
- opções: **Lotofácil** (01–25, 15 sorteadas) · **Lotomania** (00–99, 20 sorteadas) ·
  **Mega-Sena** (01–60, 6 sorteadas)

A quantidade de números por jogo não decide a modalidade: um jogo de 15 dezenas pode ser
Lotofácil ou Mega-Sena de 15. Sem `AskUserQuestion` disponível, pergunte em texto e pare.
O script também recusa rodar sem `--modalidade`.

## Passo 1 — reunir as entradas

| Entrada | Obrigatória | Formato |
|---|---|---|
| Jogos | sim | `.txt`, um jogo por linha, números separados por espaço/vírgula/`;`. Lotomania: `00` = 0 |
| Histórico | recomendada | `.csv`/`.xlsx`: planilha da Caixa (colunas `Concurso`, `Bola1..BolaN`) ou linhas `concurso d1 … dN` |
| Alegações | opcional | `.json` com números afirmados por outra fonte (ver abaixo) |

Se os jogos vieram no chat, grave-os num `.txt` sem alterar nada (repetições e erros
incluídos: são o que a validação precisa ver).

Alegações (`alegacoes.json`) — uma lista com itens como:
```json
[{"jogo": 3, "concurso": 3250, "acertos": 13},
 {"jogos": [1, 2], "sobreposicao": 11},
 {"jogo": 1, "soma": 196}, {"jogo": 2, "pares": 7}, {"jogo": 4, "valido": true}]
```

## Passo 2 — rodar

```bash
python3 <skill>/scripts/verificar_palpites.py --modalidade lotofacil|lotomania|megasena \
  --jogos jogos.txt [--historico resultados.xlsx] [--alegacoes alegacoes.json] \
  --saida verificacao [--rodar-lean]
```

Gera `verificacao/relatorio.md`, `resultado.json`, `Verificacao.lean` e, quando houve
correção mecânica (repetição, jogo duplicado), `jogos_corrigidos.txt`. Código de saída 1 =
alguma alegação não confere ou o Lean recusou algum teorema.

Lean: se `lean --version` responde, use `--rodar-lean`; o relatório lista cada teorema
recusado com a alegação correspondente. Sem Lean, entregue o `.lean` e diga que ele ainda
não foi compilado. Instalação: `curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y`
(peça autorização antes de instalar). O arquivo só usa o núcleo do Lean 4, sem Mathlib:
`lean Verificacao.lean` basta. `lean/Loterias.lean` tem os teoremas fixos (totais de
combinações, partição e média da hipergeométrica, simetria 20×0 da Lotomania).

## Passo 3 — responder

Estrutura da resposta, nesta ordem:

1. **Veredito em uma linha**: jogos válidos ou não; alegações conferem ou não; Lean
   compilou, recusou X teoremas, ou não foi executado.
2. **Correções obrigatórias**: jogos inválidos ou duplicados, com o jogo corrigido quando
   a correção é mecânica. Dezena fora da faixa ou jogo curto: mostre o problema e peça ao
   usuário a dezena; não invente.
3. **Onde melhorar**: seção 7 do relatório (trocas para reduzir sobreposição, dezenas
   ausentes, dezenas em todos os jogos, custo em apostas simples, datas ≤31 na Mega).
4. **O método bate o acaso?**: p-valor do controle aleatório. p ≥ 0,05 → "não supera o
   acaso". p < 0,05 → pergunte se os jogos foram montados olhando o mesmo histórico
   (sobreajuste) e sugira testar só em concursos posteriores à montagem.
5. Caminho dos arquivos gerados.

## Como ler os números

| Métrica | Leitura correta |
|---|---|
| z da média de acertos | ruído enquanto \|z\| < limite de Bonferroni mostrado no relatório |
| Prêmios vs esperados | esperado = hipergeométrica × concursos; diferença pequena é sorte |
| Percentil do controle | posição da carteira entre carteiras aleatórias de mesmo tamanho |
| Sobreposição acima de média+2dp | jogos que ganham e perdem juntos; trocar dezenas reduz isso |
| ⚠ na estrutura | combinação rara entre os sorteios; não muda a chance do jogo |

## Erros comuns

- Supor a modalidade pelo tamanho do jogo → sempre o Passo 0.
- Dizer "provado" sem o Lean ter rodado → diga "certificado gerado, não compilado".
- Corrigir dezena fora da faixa escolhendo outra no lugar do usuário.
- Ler z = 1,9 ou um backtest bom como evidência de previsão.
- Na Lotomania, tratar 0 acertos como azar: paga prêmio e tem a mesma chance que 20.
- Usar `100` para a dezena `00` da Lotomania.

## Integração com as skills de Lotofácil

Na Lotofácil este verificador é a camada formal: rode-o antes da
`lotofacil-auditoria-adversarial` (que faz o retroativo independente) e passe a ela
`resultado.json`. Números de cobertura vindos da `lotofacil-carteira` entram como
alegações. Hipóteses testadas aqui são registradas na `lotofacil-registro-hipoteses`.

## Testes

`python3 <skill>/tests/test_verificador.py` — erros plantados nas três modalidades,
alegação falsa, recusa sem modalidade, e um espelho em Python do `choose` do Lean que
confere os teoremas fixos.
