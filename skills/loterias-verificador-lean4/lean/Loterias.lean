/-
  Loterias.lean — núcleo verificável para Lotofácil, Lotomania e Mega-Sena.

  Só usa o núcleo do Lean 4 (sem Mathlib), para rodar com `lean Arquivo.lean`
  sem projeto Lake. Toda alegação vira um teorema provado por `decide`:
  se a alegação for falsa, o arquivo NÃO compila e o erro aponta o teorema.

  O gerador `scripts/verificar_palpites.py` copia o trecho entre os marcadores
  BEGIN-NUCLEO / END-NUCLEO para o arquivo de verificação de cada análise.
-/

set_option maxRecDepth 20000

-- BEGIN-NUCLEO
namespace Loterias

/-- Regras de uma modalidade. Dezenas válidas: `menor .. maior`. -/
structure Modalidade where
  nome      : String
  menor     : Nat
  maior     : Nat
  sorteadas : Nat
  minAposta : Nat
  maxAposta : Nat
  faixas    : List Nat   -- quantidades de acertos que pagam prêmio

/-- Lotofácil: 01–25, sorteia 15, aposta de 15 a 20, prêmios 11–15. -/
def lotofacil : Modalidade :=
  { nome := "Lotofacil", menor := 1, maior := 25, sorteadas := 15,
    minAposta := 15, maxAposta := 20, faixas := [15, 14, 13, 12, 11] }

/-- Lotomania: 00–99, sorteia 20, aposta de 50, prêmios 20–15 e 0. -/
def lotomania : Modalidade :=
  { nome := "Lotomania", menor := 0, maior := 99, sorteadas := 20,
    minAposta := 50, maxAposta := 50, faixas := [20, 19, 18, 17, 16, 15, 0] }

/-- Mega-Sena: 01–60, sorteia 6, aposta de 6 a 20, prêmios 4–6. -/
def megasena : Modalidade :=
  { nome := "Mega-Sena", menor := 1, maior := 60, sorteadas := 6,
    minAposta := 6, maxAposta := 20, faixas := [6, 5, 4] }

def Modalidade.universo (m : Modalidade) : Nat := m.maior + 1 - m.menor

/-- Verdadeiro se a lista não tem números repetidos. -/
def semRepeticao : List Nat → Bool
  | []      => true
  | x :: xs => !xs.contains x && semRepeticao xs

/-- Quantidade de números dentro da faixa da modalidade. -/
def dentroDaFaixa (m : Modalidade) (a : List Nat) : Bool :=
  a.all (fun x => Nat.ble m.menor x && Nat.ble x m.maior)

/-- Uma aposta é válida: tamanho permitido, dezenas na faixa, sem repetição. -/
def apostaValida (m : Modalidade) (a : List Nat) : Bool :=
  Nat.ble m.minAposta a.length && Nat.ble a.length m.maxAposta &&
  dentroDaFaixa m a && semRepeticao a

/-- Acertos de uma aposta contra um sorteio (ou sobreposição entre dois jogos). -/
def acertos (aposta sorteio : List Nat) : Nat :=
  (aposta.filter (fun x => sorteio.contains x)).length

def soma (a : List Nat) : Nat := a.foldl (· + ·) 0

def pares (a : List Nat) : Nat := (a.filter (fun x => x % 2 == 0)).length

/-- Verdadeiro se o jogo paga prêmio neste sorteio. -/
def premiado (m : Modalidade) (aposta sorteio : List Nat) : Bool :=
  m.faixas.contains (acertos aposta sorteio)

/-- Coeficiente binomial pela fórmula multiplicativa (cada passo é divisão exata). -/
def choose (n k : Nat) : Nat :=
  (List.range k).foldl (fun acc i => acc * (n - i) / (i + 1)) 1

/-- Número de sorteios possíveis da modalidade. -/
def totalSorteios (m : Modalidade) : Nat := choose m.universo m.sorteadas

/-- Sorteios em que uma aposta de `t` dezenas faz exatamente `k` acertos
    (numerador da hipergeométrica; o denominador é `totalSorteios m`). -/
def favoraveis (m : Modalidade) (t k : Nat) : Nat :=
  if k ≤ m.sorteadas then choose t k * choose (m.universo - t) (m.sorteadas - k) else 0

/-- Soma de `favoraveis` para k = 0 .. sorteadas (deve dar `totalSorteios`). -/
def somaFavoraveis (m : Modalidade) (t : Nat) : Nat :=
  (List.range (m.sorteadas + 1)).foldl (fun s k => s + favoraveis m t k) 0

/-- Σ k · favoraveis(k): numerador de E[acertos]. -/
def somaPonderada (m : Modalidade) (t : Nat) : Nat :=
  (List.range (m.sorteadas + 1)).foldl (fun s k => s + k * favoraveis m t k) 0

/-- Sorteios em que uma aposta de `t` dezenas ganha algum prêmio. -/
def favoraveisPremio (m : Modalidade) (t : Nat) : Nat :=
  m.faixas.foldl (fun s k => s + favoraveis m t k) 0

end Loterias
-- END-NUCLEO

open Loterias

/-! ## Teoremas de sanidade (fixos) -/

theorem total_lotofacil : totalSorteios lotofacil = 3268760 := by decide
theorem total_megasena  : totalSorteios megasena  = 50063860 := by decide
theorem total_lotomania : totalSorteios lotomania = 535983370403809682970 := by decide

/-- A hipergeométrica fecha: as faixas 0..n somam todos os sorteios. -/
theorem particao_lotofacil : somaFavoraveis lotofacil 15 = totalSorteios lotofacil := by decide
theorem particao_megasena  : somaFavoraveis megasena 6   = totalSorteios megasena  := by decide
theorem particao_lotomania : somaFavoraveis lotomania 50 = totalSorteios lotomania := by decide

/-- E[acertos] = t·n/N, escrito sem divisão: Σ k·fav(k) · N = t · n · total. -/
theorem media_lotofacil :
    somaPonderada lotofacil 15 * lotofacil.universo = 15 * 15 * totalSorteios lotofacil := by decide
theorem media_megasena :
    somaPonderada megasena 6 * megasena.universo = 6 * 6 * totalSorteios megasena := by decide
theorem media_lotomania :
    somaPonderada lotomania 50 * lotomania.universo = 50 * 20 * totalSorteios lotomania := by decide

/-- Uma única aposta simples tem exatamente um sorteio que dá o prêmio máximo. -/
theorem um_sorteio_maximo_lotofacil : favoraveis lotofacil 15 15 = 1 := by decide
theorem um_sorteio_maximo_megasena  : favoraveis megasena 6 6 = 1 := by decide

/-- Lotomania: 20 acertos e 0 acertos têm exatamente a mesma chance (simetria 50/50). -/
theorem simetria_lotomania : favoraveis lotomania 50 20 = favoraveis lotomania 50 0 := by decide

/-- Exemplo de validação. -/
theorem exemplo_valido :
    apostaValida megasena [4, 8, 15, 16, 23, 42] = true := by decide
theorem exemplo_invalido_repetido :
    apostaValida megasena [4, 4, 15, 16, 23, 42] = false := by decide
