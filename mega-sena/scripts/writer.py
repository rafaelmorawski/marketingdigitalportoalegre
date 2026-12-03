import sys, os, json, hashlib, numpy as np, pandas as pd
from math import comb, exp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from writer_util import *
O = sys.argv[1]; OUTFILE = sys.argv[2]
J = lambda f: json.load(open(os.path.join(O, f)))
RD=J('res_dezenas.json'); RE=J('res_estrutura.json'); RPL=J('res_placebo.json'); RB=J('res_backtest.json'); RR=J('res_robustez.json')
RP=J('res_premios.json'); RC=J('res_complementos.json'); RCY=J('res_ciclo.json'); RF=J('res_filtros.json'); TH=J('theory_dists.json')
df = pd.read_pickle(os.path.join(O,'clean.pkl'))
D = df[[f'd{i}' for i in range(1,7)]].values.astype(int); conc = df.concurso.values; n = len(df)
X = np.zeros((n,60)); X[np.arange(n)[:,None], D-1] = 1
era1 = conc<=1139; era2 = conc>=1140; n1=int(era1.sum()); n2=int(era2.sum())
O1 = X[era1].sum(0); O2 = X[era2].sum(0); OT = X.sum(0)
z2 = (O2-0.1*n2)/np.sqrt(0.09*n2); zT = (OT-0.1*n)/np.sqrt(0.09*n)
EB = {r['dezena']: r for r in RR['eb']['tabela']}
POP = {int(k): v for k,v in RP['popularidade']['mult'].items()}
last_c = int(conc[-1]); last_d = df.data.iloc[-1].strftime('%d/%m/%Y')
L = []
A = L.extend; a = L.append
NALL = comb(60,6)
from scipy.stats import norm as _norm
_P0 = comb(54,6)/NALL; _P1 = 6*comb(54,5)/NALL; P2MAIS = 1-_P0-_P1   # P(2+ dezenas em comum entre dois concursos)
def n_rep2(lag, mask_cur=None):
    # concursos (atuais) com 2+ dezenas em comum com o concurso 'lag' posições antes
    S_ = [set(r) for r in D]; idx = range(lag, n)
    if mask_cur is not None: idx = [i for i in idx if mask_cur[i]]
    obs = sum(1 for i in idx if len(S_[i] & S_[i-lag]) >= 2); return obs, len(idx)*P2MAIS, len(idx)
UM_EM_SENA_TOP6 = NALL/RR['ganho_implicito']['mult_sena_aprox']
import re as _re0
_af = os.path.join(O, 'auditoria.txt')
_am = _re0.search(r'(\d+)/(\d+) verificações conferem', open(_af, encoding='utf-8').readline()) if os.path.exists(_af) else None
AUD_OK, AUD_TOT = (int(_am.group(1)), int(_am.group(2))) if _am else ('?', '?')
from collections import Counter as _Counter
from itertools import combinations as _comb
_TC = _Counter(t for r_ in D for t in _comb(sorted(int(x) for x in r_), 3))
_tmax = max(_TC.values()); _tmax_list = sorted(t for t, v in _TC.items() if v == _tmax)
def _bt_exato(start=1340):
    # top-6 da era 2 por frequência acumulada, sem depender do desempate: esperança exata sobre desempates aleatórios
    cnt = np.zeros(60); hits = []
    for i in range(n):
        if conc[i] >= start:
            v6 = np.sort(cnt)[-6]; certos = cnt > v6; emp = cnt == v6; y_ = X[i].astype(bool)
            hits.append(y_[certos].sum() + (6 - certos.sum()) * y_[emp].sum() / emp.sum())
        if conc[i] >= 1140: cnt += X[i]
    h_ = np.array(hits)
    return float(h_.mean()), float((h_.mean() - 0.6) / np.sqrt(6*0.1*0.9*54/59 / len(h_))), [float(p_.mean()) for p_ in np.array_split(h_, 3)]
BTX = _bt_exato()
# ======================================================================================
A(['#'*100,
   '#  MEGA-SENA — BASE DE CONHECIMENTO ESTATÍSTICO DO HISTÓRICO COMPLETO',
   f'#  Concursos 1 a {last_c} ({df.data.iloc[0].strftime("%d/%m/%Y")} a {last_d}) — {bri(n)} sorteios, {bri(6*n)} dezenas sorteadas',
   '#  Documento para a base de conhecimento de um Projeto no Claude (português do Brasil)',
   '#'*100,
   'Versão: 1.0 — gerado em 03/12/2026 a partir da planilha "Mega-Sena_6.xlsx" (aba "MEGA SENA").',
   'Métodos: enumeração exata das 50.063.860 combinações; testes qui-quadrado com correção para amostragem',
   'sem reposição; placebo Monte Carlo (2.000 históricos uniformes simulados); backtests walk-forward fora',
   'da amostra; Empirical Bayes; modelo de popularidade dos apostadores validado fora da amostra.',
   'Convenções: vírgula decimal e ponto de milhar; "C1234" = concurso 1234; dezenas com dois dígitos.',
   'Classificação de hipóteses (protocolo do projeto): VALIDADA, PROMISSORA, EXPLORATÓRIA, REJEITADA, INCONCLUSIVA.'])
# ---------------- 0
A(h1('0. COMO USAR ESTE ARQUIVO (leia primeiro)'))
A(['Este arquivo condensa TUDO o que o histórico da Mega-Sena permite afirmar com evidência: o que é acaso,',
   'o que não é, o que tem ganho medido fora da amostra e o que já foi testado e rejeitado. Os números foram',
   'calculados por programa a partir da planilha e conferidos por recontagem independente (ver Apêndice C).',
   '',
   'Regras para o assistente do projeto ao usar este arquivo:',
   ' 1. Responder em português. Nunca prometer acerto nem chamar de "previsão" o que é só descrição do passado.',
   ' 2. A chance da sena de uma combinação é 1 em 50.063.860. Nenhum método aqui muda isso de forma relevante',
   f'    (o melhor efeito medido leva, no máximo estimado, a ~1 em {br(UM_EM_SENA_TOP6/1e6,0)} milhões e pode desaparecer — seção 4.4).',
   ' 3. Separar PROBABILIDADE (chance de acertar) de VALOR (quanto se recebe se acertar). Quase toda alavanca',
   '    real está no valor: evitar combinações populares reduz a divisão do prêmio (seção 10.5 e 10.7).',
   ' 4. Antes de afirmar que algo "funciona", consultar o Registro de Hipóteses (seção 11). Se já foi',
   '    REJEITADA, dizer isso com o número. Hipótese nova: definir o teste e a regra de sucesso ANTES de olhar.',
   ' 5. Atrasos, ciclos, quentes/frias, pares "amigos" são DESCRITIVOS: foram testados e não predizem (seção 9).',
   ' 6. Filtros estruturais (soma, pares/ímpares, linhas, etc.) não aumentam a probabilidade por combinação;',
   '    um filtro "acerta" exatamente na proporção do espaço que ele mantém (seção 6.9).',
   ' 7. Ao receber concursos novos, atualizar as contagens da era 2 e a fórmula de encolhimento (seção 4.4)',
   '    e registrar o resultado dos testes pré-registrados (seção 12.4).',
   '',
   'Instrução sugerida para colar no campo de instruções do Projeto:',
   '  "Você é um pesquisador estatístico da Mega-Sena. Use o arquivo de base de conhecimento como fonte',
   '   principal. Toda afirmação precisa de número e de comparação com o acaso (0,6 acerto por jogo de 6;',
   '   10% por dezena por concurso). Classifique hipóteses como VALIDADA, PROMISSORA, EXPLORATÓRIA, REJEITADA',
   '   ou INCONCLUSIVA. Não prometa acertos. Ao montar jogos: (1) cobertura e orçamento; (2) evitar',
   '   combinações populares; (3) peso de frequência da era 2 só como desempate leve; (4) portão de',
   '   exposição — nenhuma dezena em mais de ~70% dos jogos sem motivo escrito; (5) controle aleatório do',
   '   mesmo tamanho para comparar no pós-mortem."',
   '',
   'Mapa: 1 Resumo | 2 Dados e regimes | 3 Constantes exatas | 4 Frequência das dezenas | 5 Atrasos e ciclos |',
   '      6 Estrutura x teoria | 7 Pares, trios, repetições | 8 Testes de aleatoriedade | 9 Backtests |',
   '      10 Prêmios e apostadores | 11 Registro de hipóteses | 12 Diretrizes | 13 Limitações |',
   '      Apêndice A histórico completo | B distribuições exatas | C reprodutibilidade',
   '',
   'Definições usadas em todo o arquivo:',
   ' - ERA 1 = C1 a C1139 (1996-2009). ERA 2 = C1140 a hoje (desde 31/12/2009). Ver 2.4.',
   ' - Atraso atual = concursos desde a última saída (0 = saiu no último). Atraso máximo = maior sequência',
   '   de concursos sem sair. Intervalo = diferença entre dois concursos consecutivos em que a dezena saiu.',
   ' - Ciclo = número de concursos até todas as 60 dezenas saírem ao menos uma vez; então recomeça.',
   ' - z = (observado - esperado) / desvio-padrão sob o acaso. |z| > 2 é comum quando se olham 60 dezenas.',
   ' - X²c = qui-quadrado corrigido para 6 dezenas distintas por sorteio (divide-se o X² por 54/59; ver 3.3).',
   ' - Placebo = mesma estatística calculada em 2.000 históricos simulados uniformes do mesmo tamanho;',
   '   p_placebo = fração dos simulados tão extremos quanto o real.',
   ' - pop4 = popularidade de um sorteio entre apostadores: ganhadores da quadra / (apostas x P(quadra)),',
   '   normalizado (1,00 = típico). Ver 10.5.'])
# ---------------- 1
fr = RD['freq']; per = RE['persistencia']; ll = RB['logloss']['era_alpha2500']
bt = RB['estrategias_era2']['freq_acum_era']; eb = RR['eb']
A(h1('1. RESUMO EXECUTIVO — O QUE O HISTÓRICO ENSINA'))
A([f' 1. DADOS ÍNTEGROS: {bri(n)} concursos contíguos (1 a {last_c}), sem duplicatas, dezenas 1-60 sem repetição',
   '    no mesmo sorteio, datas crescentes. As bolas estão em ORDEM CRESCENTE (a ordem de extração não existe',
   '    na planilha). Arrecadação só a partir do C1077 (2009).',
   ' 2. QUASE TUDO É ACASO: soma, pares/ímpares, baixas/altas, linhas e colunas do volante, primos, Fibonacci,',
   '    consecutivos, moldura, quadrantes, amplitude, intervalos entre saídas, ciclos, pares, trios e',
   '    sobreposição entre concursos batem com a teoria exata do sorteio uniforme.',
   f' 3. EXCEÇÃO VALIDADA (retrospectiva): na ERA 2 (globo único, C1140+) as frequências das dezenas NÃO são',
   f'    uniformes: X²c = {br(RE["digitos"]["era2_C1140_"]["por_dezena"]["X2c"],1)} (gl 59), p_placebo = {pv(RPL["X2c_era2"]["p_sup"])}; e o desvio PERSISTE: correlação média',
   f'    entre 4 sub-blocos = {br(RPL["rho_era2_4blocos"]["obs"],3)} (nenhum dos 2.000 placebos chegou lá). Na ERA 1 não há desvio',
   f'    (p_placebo = {pv(RPL["X2c_era1"]["p_sup"])}). Destaque: dezena 10 = {int(O2[9])} saídas na era 2 contra {br(0.1*n2,1)} esperadas (z = +{br(z2[9],2)}),',
   '    acima do esperado nos 4 sub-blocos.',
   f' 4. O EFEITO É PEQUENO: após encolhimento (Empirical Bayes) as chances por concurso vão de ~{br(min(r["p_encolhida"] for r in eb["tabela"])*100,1)}% (dezena 21)',
   f'    a ~{br(max(r["p_encolhida"] for r in eb["tabela"])*100,1)}% (dezena 10), contra 10% do acaso. Fora da amostra (walk-forward C1340-C{last_c}) o top-6',
   f'    da era 2 fez {br(bt["media"],3)} acerto/jogo contra 0,600 (z = +{br(bt["z"],2)}; sem depender do desempate, {br(BTX[0],3)},',
   f'    z = +{br(BTX[1],2)}); o modelo probabilístico venceu os 400 placebos em log-loss. Isso não torna a',
   '    aposta lucrativa (payout ~33%).',
   ' 5. CRENÇAS POPULARES REJEITADAS: quentes de curto prazo, frias, atrasadas, repetir o concurso anterior,',
   '    dezenas faltantes do ciclo, pares/trios "amigos" — nenhuma supera o acaso de forma consistente.',
   f' 6. EXPLORATÓRIO: o concurso seguinte repete 2+ dezenas do anterior MENOS que o esperado ({int(RPL["rep1_n2mais"]["obs"])} vs',
   f'    {br(RPL["rep1_n2mais"]["media_nula"],0)}; p_placebo = {pv(RPL["rep1_n2mais"]["p_inf"])}); aparece nas duas eras; efeito prático desprezível.',
   f' 7. Nenhuma sena se repetiu (esperado 0,10); {len(RD["sobreposicao"]["pares_com_5"])} pares de concursos repetiram uma quina (esperado {br(RD["sobreposicao"]["esp"]["5"],1)}).',
   f' 8. CICLO: {RD["ciclos"]["n_ciclos"]} ciclos completos, média {br(RD["ciclos"]["media_obs"],1)} concursos (teoria {br(RD["ciclos"]["media_teor"],1)}). Ciclo aberto desde C{RD["ciclos"]["ciclo_aberto"]["inicio"]}',
   f'    com {RD["ciclos"]["ciclo_aberto"]["n_faltam"]} faltantes — faltante não sai mais (taxa {br(RCY["P_sai_faltante"]*100,2)}% vs {br(RCY["P_sai_ja_saiu"]*100,2)}% das já sorteadas).',
   f' 9. PRÊMIOS: houve ganhador da sena em {br(RP["sena"]["pct"],1)}% dos concursos ({RP["sena"]["concursos_com_ganhador"]} de {bri(n)}; {RP["sena"]["total_ganhadores"]} ganhadores).',
   f'    O payout é ~33% da arrecadação: {bi(RP["arrecadacao"]["premios_pagos"])} pagos de {bi(RP["arrecadacao"]["total"])} arrecadados (C1077-C{last_c}),',
   '    ou seja, cada R$ 1,00 apostado devolve em média ~R$ 0,33 em prêmios brutos.',
   '10. O PREVISÍVEL É O APOSTADOR: a popularidade das dezenas (medida pelos ganhadores da quadra por real',
   f'    arrecadado) é estável: R² fora da amostra {br(RP["popularidade"]["R2_oos_temporal"],2)}-{br(RP["popularidade"]["R2_modelo2_oos_par_impar"],2)}; pesos replicam com ρ = {br(RP["popularidade"]["spearman_betas_metades"],2)}-{br(RP["popularidade"]["spearman_betas_par_impar"],2)}.',
   '    Mais populares: 13, 05, 07, 03, 10, 17, 09, 12. Menos populares: 40, 50, 41, 52, 30, 31, 51, 59.',
   '11. POPULARIDADE MUDA O VALOR, NÃO A CHANCE: no quintil de sorteios mais populares houve 2,0x os',
   '    ganhadores de sena esperados; no menos popular, 0,51x. Virada 2018 (05-10-12-18-25-33): 52 ganhadores',
   '    para ~5 esperados. Escolher combinações impopulares é a alavanca de valor esperado com melhor evidência.',
   '12. PREÇO IMPLÍCITO: quadra/arrecadação recupera o preço oficial da aposta (±5%), o que permite estimar',
   f'    quantas combinações foram apostadas em cada concurso (ex.: Virada 2025 ≈ {br(RP["virada"][-1]["apostas_estimadas"]/1e6,0)} milhões).',
   f'13. ESTADO APÓS C{last_c} ({last_d}): aposta simples R$ 6,00 (desde C2887); acumulado {mi(RC["premios_recentes"]["acumulado_atual"])};',
   f'    estimativa do C{last_c+1}: {mi(RC["premios_recentes"]["estimativa_prox"])}; reserva da Mega da Virada: {mi(RC["premios_recentes"]["acum_virada_atual"])};',
   f'    {RP["acumulacao"]["sequencia_atual"]} concursos seguidos sem ganhador (desde C{RP["acumulacao"]["seq_atual_desde"]}).'])
# ---------------- 2
A(h1('2. OS DADOS: DICIONÁRIO, QUALIDADE E REGIMES'))
A(h2('2.1 Colunas da planilha'))
A(table(['Coluna','Conteúdo / observação'], [
 ['Concurso','número do concurso, inteiro, 1 a %d, contíguo e único' % last_c],
 ['Data do Sorteio','texto dd/mm/aaaa (todas válidas)'],
 ['Bola1..Bola6','as 6 dezenas EM ORDEM CRESCENTE (não é a ordem de extração)'],
 ['Ganhadores 6 acertos','nº de ganhadores da sena (0 a 52)'],
 ['Cidade / UF','preenchida em 641 dos 664 concursos com ganhador; formato "UF" (antigo) ou "CIDADE/UF"'],
 ['Rateio 6/5/4 acertos','prêmio por ganhador (texto "R$1.234,56"; valores nominais, sem correção pela inflação)'],
 ['Ganhadores 5 / 4','quina (4 a 7.688) e quadra (683 a 308.315)'],
 ['Acumulado 6 acertos','valor acumulado para o concurso seguinte'],
 ['Arrecadação Total','zerada até C1076 (exceto C106, C116, C928, C1037, C1046, C1052; C994 = R$ 0,01)'],
 ['Estimativa prêmio','estimativa da sena do próximo concurso (zerada nos concursos antigos)'],
 ['Acumulado ... Virada','reserva para a Mega da Virada (a partir do C993)'],
 ['Observação','896 notas de texto (acúmulo, estimativa, "sorteio em estúdio de TV", avisos)'],
], aligns=['l','l']))
A(h2('2.2 Qualidade (todas as verificações rodaram por inteiro)'))
A([f' - {bri(n)} linhas = {bri(n)} concursos distintos; sequência 1..{last_c} sem lacunas.',
   ' - Dezenas: todas inteiras entre 1 e 60; 6 distintas em cada sorteio; 100% das linhas em ordem crescente.',
   ' - Datas: estritamente crescentes. Intervalos entre sorteios, em dias (nº de casos): ' + ', '.join(f'{k} ({bri(v)})' for k,v in df.data.diff().dt.days.dropna().astype(int).value_counts().sort_index().items()) + '.',
   '   1 dia = semanas especiais (C1761 e C3076-C3079); 8 a 15 dias = quase sempre a pausa antes do sorteio de',
   '   31/12, além de alguns casos em 1998-2000 e do C3010 (24/05/2026).',
   ' - Valores monetários: 100% convertidos sem erro. C994 tem arrecadação R$ 0,01 (marcador; excluído).',
   ' - Cidade/UF: 23 concursos antigos (C24 a C190) têm ganhador mas a UF está só em "Observação"; cidades com',
   '   vários ganhadores aparecem uma única vez (29 concursos com menos cidades que ganhadores — não é erro);',
   '   "CANAL ELETRONICO" = aposta pela internet (aparece em concursos com ganhador desde 2019).',
   ' - Nenhuma inconsistência encontrada nas dezenas. Não há dados ausentes nas colunas de sorteio.'])
A(h2('2.3 Calendário (frequência dos sorteios ao longo do tempo)'))
A([' - 1996: semanal (segundas, depois domingos). 1997: semanal aos domingos.',
   ' - C109 (04/04/1998) em diante: semanal aos sábados.',
   ' - C283 (01/08/2001) em diante: duas vezes por semana (quarta e sábado); ~100-105 sorteios/ano.',
   ' - 2015-2023: semanas especiais com sorteios extras às terças/quintas (110-120 sorteios/ano).',
   ' - C2553 (10/01/2023): primeira semana terça/quinta/sábado; de 2024 em diante, 3 sorteios/semana',
   '   (140 em 2024, 144 em 2025).',
   ' - 2026: sorteios de domingo (C3010, 24/05/2026, "Mega-Sena 30 Anos", e outros); o último sábado foi o',
   '   C3074 (24/10/2026); semana de sorteios diários C3075-C3079 (26 a 30/10/2026); em novembro/2026 o',
   '   padrão observado é terça/quinta/domingo.',
   ' - Fim de ano: sorteio em 31/12 desde 1998; Mega da Virada desde C1140 (31/12/2009), sempre com',
   '   ganhador da sena desde então. A Virada de 2025 está registrada como 01/01/2026 (C2955).',
   ' - Sorteios por ano: ' + ', '.join(f'{k}: {v}' for k,v in df.groupby(df.data.dt.year).size().items()) + '.'])
A(h2('2.4 Regimes físicos do sorteio (ERA 1 x ERA 2)'))
A([' - ERA 1 = C1 a C1139: segundo reportagens encontradas em busca na web (InfoMoney / Olhar Digital), até',
   '   2009 o sorteio usava dois globos ("grades giratórias") e, desde 31/12/2009, um globo único com bolas',
   '   numeradas de 01 a 60, coloridas pelo algarismo final. ATENÇÃO: não foi possível confirmar em fonte',
   '   oficial da Caixa nesta sessão (acesso às páginas bloqueado); trate como informação jornalística.',
   ' - ERA 2 = C1140 (31/12/2009) a hoje = 1.954 concursos.',
   ' - A divisão C1139/C1140 foi escolhida pela informação externa ANTES de olhar os resultados por era; os',
   '   testes por era não são resultado de "garimpo" de pontos de corte. Mesmo sem a informação externa, a',
   '   persistência interna da era 2 (seção 4.3) se sustenta por si.'])
# ---------------- 3
A(h1('3. CONSTANTES MATEMÁTICAS EXATAS (use estes números, não estimativas)'))
A(h2('3.1 Um jogo de 6 dezenas'))
dist = RC['dist_acertos_jogo6']
rows = []
for j in range(7):
    p = dist[str(j)]
    rows.append([str(j), br(p*100,6)+'%', '1 em '+br(1/p,1)])
A(table(['Acertos','Probabilidade','Equivale a'], rows))
A([f' - Combinações possíveis: C(60,6) = 50.063.860. Acertos esperados por jogo: 0,600; desvio-padrão 0,703.',
   ' - Prêmios: sena (6), quina (5), quadra (4). Terno (3) não é premiado.',
   ' - Variância exata de acertos de um jogo: 6 x 0,1 x 0,9 x 54/59 = 0,4942.'])
A(h2('3.2 Apostas de 6 a 20 dezenas (preço base R$ 6,00, vigente desde o C2887, 12/07/2025)'))
rows=[[str(t['k']), bri(t['combinacoes']), brl(t['preco']), '1 em '+bri(t['P_sena_1_em']), '1 em '+br(t['P_quina_1_em'],1), '1 em '+br(t['P_quadra_1_em'],1)] for t in RC['tabela_apostas']]
A(table(['Dezenas','Combinações','Preço','P(sena)','P(exatamente 5 das 6)','P(exatamente 4 das 6)'], rows))
A([' - Preço = C(k,6) x R$ 6,00. A probabilidade por real gasto é a mesma para qualquer k (aposta de k dezenas',
   '   = C(k,6) jogos simples sobrepostos). Apostar mais dezenas não melhora o custo-benefício da sena.'])
A(h2('3.3 Por dezena e correção do qui-quadrado'))
A([' - Cada dezena sai com probabilidade 6/60 = 10% em cada concurso. Em n concursos: esperado 0,1n;',
   '   desvio-padrão raiz(0,09n). Com n = 3.093: esperado 309,3 e dp 16,68.',
   ' - As 6 dezenas de um sorteio são distintas, o que cria covariância negativa (-0,09/59 por concurso).',
   '   Por isso o X² de Pearson das 60 frequências segue (54/59) x qui-quadrado(59): divide-se o X² por',
   '   0,9153 antes de consultar a tabela (X²c). Sem essa correção os testes ficam conservadores.',
   ' - Mesmo fator para grupos de dezenas (linhas, finais, etc.).'])
A(h2('3.4 Intervalos e atrasos sob o acaso'))
A([' - Intervalo entre saídas: geométrico, P(g) = 0,9^(g-1) x 0,1; média 10 concursos.',
   ' - Probabilidade de uma dezena ficar k concursos seguidos sem sair: 0,9^k.',
   '   k=10: 34,9% | k=20: 12,2% | k=30: 4,24% | k=40: 1,48% | k=50: 0,52% | k=70: 0,064% | k=100: 0,0027%.',
   f' - Com 60 dezenas e {bri(n)} concursos, o maior atraso histórico esperado sob o acaso é ~{br(RPL["atraso_max_global"]["media_nula"],0)} (placebo; 90% entre',
   f'   {br(RPL["atraso_max_global"]["p5"],0)} e {br(RPL["atraso_max_global"]["p95"],0)}). O maior atraso atual entre as 60 dezenas costuma ser ~{br(RPL["atraso_atual_max"]["media_nula"],0)} (90% entre {br(RPL["atraso_atual_max"]["p5"],0)} e {br(RPL["atraso_atual_max"]["p95"],0)}).'])
A(h2('3.5 Repetição entre dois concursos quaisquer (hipergeométrica)'))
pov = {int(k): v for k,v in RD['sobreposicao']['esp'].items()}; npairs = RD['sobreposicao']['n_pares_concursos']
A(['   Dezenas em comum: 0 = 51,588% | 1 = 37,902% | 2 = 9,475% | 3 = 0,991% | 4 = 0,0429% | 5 = 0,00065% | 6 = 0,000002%',
   '   Média: 0,6 dezena repetida.'])
A(h2('3.6 Ciclo das 60 dezenas (cadeia de Markov exata)'))
pm = RD['ciclos']['pmf_teor_1a120']; cdf = np.cumsum(pm)
A([f' - Duração média teórica: {br(RD["ciclos"]["media_teor"],2)} concursos; mediana {RD["ciclos"]["mediana_teor"]}; 10% dos ciclos <= {RD["ciclos"]["p10_teor"]}; 90% <= {RD["ciclos"]["p90_teor"]}.',
   '   P(ciclo <= k): ' + ' | '.join(f'k={k}: {br(cdf[k-1]*100,1)}%' for k in [30,35,40,45,50,60,70,80,100])])
A(h2('3.7 Pares e trios'))
A([f' - Esperado por par em n concursos: n x 30/3.540 (n = {bri(n)}: {br(RD["pares"]["esperado"],2)}). Pares possíveis: 1.770.',
   f' - Esperado por trio: n x 120/205.320 (n = {bri(n)}: {br(RD["trios"]["esperado"],3)}). Trios possíveis: 34.220.'])
# ---------------- 4
A(h1('4. FREQUÊNCIA DAS DEZENAS (TOTAL, POR ERA, ENCOLHIDA) — TABELA A'))
A([f'Esperado: total {br(0.1*n,1)} | era 1 ({bri(n1)} concursos) {br(0.1*n1,1)} | era 2 ({bri(n2)} concursos) {br(0.1*n2,1)}.',
   'P_enc = probabilidade por concurso estimada para a era 2 com encolhimento Empirical Bayes (seção 4.4).',
   'P(>10%) = probabilidade posterior de a taxa real da dezena (era 2) ser maior que 10%.',
   'Pop = multiplicador de popularidade entre apostadores (1,00 = típico; seção 10.5).',''])
rows=[]
for d in range(1,61):
    e = EB[d]
    rows.append([dz(d), bri(OT[d-1]), sgn(zT[d-1]), bri(O1[d-1]), bri(O2[d-1]), sgn(z2[d-1]), br(e['p_encolhida']*100,2)+'%', br(e['P_taxa_maior_10pct'],3), br(POP[d],3)])
A(table(['Dez','Total','z total','Era 1','Era 2','z era 2','P_enc','P(>10%)','Pop'], rows))
A(h2('4.1 Rankings rápidos'))
oT = np.argsort(-OT); o2 = np.argsort(-O2)
A([' - Mais sorteadas (total): ' + ', '.join(f'{dz(i+1)} ({int(OT[i])})' for i in oT[:10]),
   ' - Menos sorteadas (total): ' + ', '.join(f'{dz(i+1)} ({int(OT[i])})' for i in oT[::-1][:10]),
   ' - Mais sorteadas (era 2): ' + ', '.join(f'{dz(i+1)} ({int(O2[i])})' for i in o2[:10]),
   ' - Menos sorteadas (era 2): ' + ', '.join(f'{dz(i+1)} ({int(O2[i])})' for i in o2[::-1][:10])])
A(h2('4.2 Testes de uniformidade'))
dg = RE['digitos']
rows=[['Todo o histórico (C1-C%d)'%last_c, br(fr['X2_bruto'],2), br(fr['X2_corrigido'],2), pv(fr['p_valor']), pv(RPL['X2c_total']['p_sup'])],
      ['Era 1 (C1-C1139)', '-', br(dg['era1_C1_C1139']['por_dezena']['X2c'],2), pv(dg['era1_C1_C1139']['por_dezena']['p']), pv(RPL['X2c_era1']['p_sup'])],
      ['Era 2 (C1140-C%d)'%last_c, '-', br(dg['era2_C1140_']['por_dezena']['X2c'],2), pv(dg['era2_C1140_']['por_dezena']['p']), pv(RPL['X2c_era2']['p_sup'])]]
A(table(['Período','X² bruto','X²c (gl 59)','p (qui-quadrado)','p (placebo)'], rows))
A([f' - Sob o acaso o X²c médio é 59 (placebo: {br(RPL["X2c_total"]["media_nula"],1)}; 95% abaixo de {br(RPL["X2c_total"]["p95"],1)}).',
   f' - Bonferroni para 60 dezenas (5%): |z| > {br(fr["z_bonferroni_5pct"],2)}. No total só a 26 passa (z = {br(zT[25],2)}); a 10 fica no limite (z = +{br(zT[9],2)}).',
   f'   Na era 2 a 10 passa com folga (z = +{br(z2[9],2)}; p_placebo do maior z = {pv(RPL["max_z_era2"]["p_sup"])}).',
   f' - Dezenas com |z| > 2 no total: {fr["n_dezenas_abs_z_gt_2"]} (esperado ~2,7 sob o acaso).',
   ' - Blocos de ~515 concursos (todo o histórico):'])
rows=[[f"C{b['de']}-C{b['ate']}", f"{b['data_de'][:4]}-{b['data_ate'][:4]}", br(b['X2c'],1), pv(b['p']), dzs(b['top5']), dzs(b['bottom5'])] for b in RD['blocos']['blocos']]
A(table(['Bloco','Anos','X²c','p','5 mais','5 menos'], rows))
A([f'   Homogeneidade entre os 6 blocos: X²c = {br(RD["blocos"]["homog_X2c"],1)}, gl {RD["blocos"]["gl"]}, p = {pv(RD["blocos"]["p"])}.'])
A(h2('4.3 Persistência no tempo (o teste que separa viés de acaso)'))
A(['Se uma dezena é favorecida por algo físico, quem sai mais num período tende a sair mais no seguinte.',
   'Correlação de Spearman entre as 60 frequências de dois períodos (sob o acaso, média 0):'])
rows=[['Todo o histórico: 1ª metade x 2ª metade', br(RD['metades']['spearman'],3), pv(RPL['rho_metades']['p_sup'])],
      ['Era 1 x Era 2', br(per['spearman_era1_era2'],3), pv(per['p_era1_era2'])+' (assint.)'],
      ['Era 1: metades', br(per['spearman_era1_metades'],3), pv(RPL['rho_era1_metades']['p_sup'])],
      ['Era 2: metades', br(per['spearman_era2_metades'],3), pv(RPL['rho_era2_metades']['p_sup'])],
      ['Era 2: média das 6 correlações entre 4 sub-blocos', br(RPL['rho_era2_4blocos']['obs'],3), pv(RPL['rho_era2_4blocos']['p_sup'])+' (0 de 2.000)']]
A(table(['Comparação','ρ','p_placebo'], rows, aligns=['l','r','r']))
sb = RR['subblocos']; rm = RR['rho_matriz']
A(['', 'Matriz de correlação entre os 4 sub-blocos da era 2:'])
rows=[]
for i in range(4):
    rows.append([f"S{i+1} C{sb[i]['de']}-C{sb[i]['ate']}"] + [br(rm[i][j],3) for j in range(4)])
A(table(['Sub-bloco','S1','S2','S3','S4'], rows))
A([f' - Cada sub-bloco x soma dos outros três: S1 {br(RR["lobo_rho"][0],2)} | S2 {br(RR["lobo_rho"][1],2)} | S3 {br(RR["lobo_rho"][2],2)} | S4 {br(RR["lobo_rho"][3],2)}.',
   '   O 1º sub-bloco (2009-2014) quase não acompanha; a persistência é forte de C1629 em diante e MAIS',
   '   forte no período recente (S4). Possível troca de jogo de bolas/equipamento por volta de 2014 (hipótese).'])
zs = {int(k): v for k,v in RR['z_subblocos'].items()}
cons_pos = [d for d in range(1,61) if all(x>0 for x in zs[d])]; cons_neg = [d for d in range(1,61) if all(x<0 for x in zs[d])]
cons_pos.sort(key=lambda d: -sum(zs[d])); cons_neg.sort(key=lambda d: sum(zs[d]))
A([' - Acima do esperado nos 4 sub-blocos: ' + ', '.join(f'{dz(d)} (z: ' + '/'.join(br(x,1) for x in zs[d]) + ')' for d in cons_pos[:8]),
   ' - Abaixo do esperado nos 4 sub-blocos: ' + ', '.join(f'{dz(d)} (z: ' + '/'.join(br(x,1) for x in zs[d]) + ')' for d in cons_neg[:8]),
   f'   (Sob o acaso, cada dezena tem 2 x (1/2)^4 = 12,5% de chance de manter o sinal; esperado ~7,5 de 60; observado {len(cons_pos)+len(cons_neg)}.)',
   f' - Dezena 10: CUSUM (saídas - 10% acumulado) tem mínimo no C{RR["dez10_cusum_min"]["concurso"]}; desde então sobe (com oscilações) até +{br(float(np.cumsum(X[:,9]-0.1)[-1]),1)};',
   f'   em janelas móveis de 300 concursos da era 2 ficou acima do esperado (30) em {br(RR["dez10_rolling300"]["frac_acima_esperado"]*100,1)}% do tempo (mín {br(RR["dez10_rolling300"]["min"],0)}, máx {br(RR["dez10_rolling300"]["max"],0)}).'])
A(h2('4.4 Tamanho real do efeito (Empirical Bayes) e fórmula de atualização'))
gi = RR['ganho_implicito']
A([f' - Desvio-padrão das taxas reais entre dezenas (era 2): τ = {br(eb["tau"]*100,2)} ponto percentual (taxas reais ~ entre 9% e 11%).',
   f' - Peso dos dados hoje (m = {bri(eb["n_era2"])} concursos): w = {br(eb["peso_dados"],3)} (equivale a um "prior" de {bri(eb["alpha_equivalente"])} concursos).',
   ' - Fórmula para cada dezena i (atualize a cada concurso novo):',
   f'     p_i = 0,10 + w x (O_i/m - 0,10),   w = τ² / (τ² + 0,09/m),   τ = {br(eb["tau"],4)}',
   '     (O_i = saídas da dezena na era 2; m = concursos da era 2; 0,09/m = variância de O_i/m sob o acaso.)',
   '     Reestimar τ de tempos em tempos: τ² = max(média das 60 dezenas de (O_i/m - 0,10)² - 0,09/m, 0).',
   '     (A média das 60 taxas é exatamente 0,10, por isso a variância é tomada em torno de 0,10, dividindo por 60.)',
   f' - Top-6 encolhido hoje: {dzs(RR["top6_encolhidas"])} -> acertos esperados {br(gi["acertos_esperados"],3)} por jogo (+{br((gi["acertos_esperados"]/0.6-1)*100,1)}%).',
   f'   Multiplicadores APROXIMADOS (modelo multiplicativo; supõem que o viés continue): sena x{br(gi["mult_sena_aprox"],2)}, quina x{br(gi["mult_quina_aprox"],2)},',
   f'   quadra x{br(gi["mult_quadra_aprox"],2)}. Em termos absolutos a sena iria de 1 em 50,1 milhões para ~1 em {br(50.063860/gi["mult_sena_aprox"],0)} milhões.',
   ' - Limites: (a) efeito pequeno; (b) o viés é do equipamento/bolas e pode sumir a qualquer troca; (c) a',
   '   dezena 10 é também popular entre apostadores (x1,17), o que reduz o valor de um prêmio que a contenha.'])
# ---------------- 5
A(h1('5. ATRASOS, INTERVALOS E CICLOS — TABELA B'))
gp = RD['gaps']
A([f'Intervalos observados: {bri(gp["n_gaps"])}; média {br(gp["media"],3)} (teoria 10,000); aderência à geométrica: X² = {br(gp["X2"],1)}, gl {gp["gl"]}, p = {pv(gp["p_aprox"])}.',
   f'Maior intervalo da história: {gp["max_gap_global"]} (atraso de {gp["max_gap_global"]-1} concursos). Sob o acaso o maior atraso esperado é ~{br(RPL["atraso_max_global"]["media_nula"],0)} (p_placebo {pv(RPL["atraso_max_global"]["p_sup"])}).',
   f'Janelas = saídas nos últimos N concursos (esperado 0,1N). Atraso atual em relação ao C{last_c}.',''])
at = RD['atrasos']; jw = RD['janelas']
rows=[]
for d in range(1,61):
    i=d-1
    rows.append([dz(d), str(jw['10'][i]), str(jw['25'][i]), str(jw['50'][i]), str(jw['100'][i]), str(jw['300'][i]), str(at['atraso_atual'][i]), str(at['atraso_max'][i]), at['atraso_max_onde'][i], 'C'+str(at['ultima_aparicao'][i]), br(at['gap_medio'][i],2)])
A(table(['Dez','Últ10','Últ25','Últ50','Últ100','Últ300','Atraso','At.máx','Onde (máx)','Última','Interv.méd'], rows))
oa = np.argsort(-np.array(at['atraso_atual']))
A(h2('5.1 Maiores atrasos atuais'))
A(['   ' + ', '.join(f'{dz(i+1)} ({at["atraso_atual"][i]})' for i in oa[:15]),
   f'   O maior atraso atual ({at["atraso_atual"][oa[0]]}) é típico: sob o acaso o maior atraso entre 60 dezenas tem média {br(RPL["atraso_atual_max"]["media_nula"],1)} (p_placebo {pv(RPL["atraso_atual_max"]["p_sup"])}).',
   '   Estratégia "jogar nas mais atrasadas": %s acerto/jogo contra 0,600 (z = %s) — NÃO funciona.' % (br(RB['estrategias_global']['atrasadas']['media'],3), sgn(RB['estrategias_global']['atrasadas']['z'])) ])
omx = np.argsort(-np.array(at['atraso_max']))
A(h2('5.2 Maiores atrasos de toda a história'))
A(['   ' + ', '.join(f'{dz(i+1)}: {at["atraso_max"][i]} ({at["atraso_max_onde"][i]})' for i in omx[:10])])
cy = RD['ciclos']
A(h2('5.3 Ciclos das 60 dezenas'))
A([f' - Ciclos completos: {cy["n_ciclos"]}; média {br(cy["media_obs"],2)} (teoria {br(cy["media_teor"],2)}); mediana {br(cy["mediana_obs"],0)} (teoria {cy["mediana_teor"]}); mínimo {cy["min"]}; máximo {cy["max"]}.',
   f'   Aderência à distribuição exata: X² = {br(cy["X2"],1)}, gl {cy["gl"]}, p = {pv(cy["p"])}; média vs placebo: p = {pv(RPL["ciclo_media"]["p_sup"])}.',
   ' - Últimos ciclos: ' + '; '.join(f'C{c["inicio"]}-C{c["fim"]} ({c["len"]})' for c in cy['ultimos']),
   f' - CICLO ABERTO: começou no C{cy["ciclo_aberto"]["inicio"]}, {cy["ciclo_aberto"]["concursos_ate_agora"]} concursos até o C{last_c}; faltam {cy["ciclo_aberto"]["n_faltam"]} dezenas:',
   '     ' + dzs(cy['ciclo_aberto']['faltam']),
   f' - TESTE da crença "faltantes do ciclo saem mais": taxa das faltantes = {br(RCY["P_sai_faltante"]*100,2)}% ({bri(RCY["n_faltante"])} oportunidades) contra',
   f'   {br(RCY["P_sai_ja_saiu"]*100,2)}% das já sorteadas (z = {sgn(RCY["z_faltante_vs_10pct"])}). Quando faltam 1 a 3: {br(RCY["por_qtd_faltantes"]["1-3"]["taxa"]*100,2)}%; 4 a 6: {br(RCY["por_qtd_faltantes"]["4-6"]["taxa"]*100,2)}%. REJEITADA.'])
# ---------------- 6
A(h1('6. ESTRUTURA DOS SORTEIOS: OBSERVADO x TEÓRICO EXATO'))
A(['Teoria = contagem exata nas 50.063.860 combinações. Teste qui-quadrado com classes agregadas (esperado >= 5).',
   'p por era: E1 = C1-C1139, E2 = C1140+. Com ~45 testes nesta seção e na 8, espera-se ~2 com p < 0,05 por acaso.'])
def disc_table(nm, title, keyfmt=None, show_mean=True):
    t = RE['atributos'][nm]['total']; e1 = RE['atributos'][nm]['era1']; e2 = RE['atributos'][nm]['era2']
    A(h2(title))
    rows=[]
    for k,o,po,pt in zip(t['chaves'], t['obs'], t['pct_obs'], t['pct_teor']):
        kk = keyfmt(k) if keyfmt else str(k)
        rows.append([kk, bri(o), br(po,2)+'%', br(pt,3)+'%'])
    A(table(['Valor','Sorteios','% obs','% teórico'], rows))
    mtxt = f'Média obs {br(t["media_obs"],3)} x teórica {br(t["media_teor"],3)} | ' if show_mean else ''
    A([f'   {mtxt}X² = {br(t["X2"],1)}, gl {t["gl"]}, p = {pv(t["p"])} | p E1 = {pv(e1["p"])}, p E2 = {pv(e2["p"])}'])
A(h2('6.1 Soma das 6 dezenas (faixas)'))
sm = RE['atributos']['soma']['total']
rows=[[f['faixa'], bri(f['n_obs']), br(f['pct_obs'],2)+'%', br(f['pct_teor'],2)+'%'] for f in RE['soma_faixas']]
A(table(['Faixa','Sorteios','% obs','% teórico'], rows))
A([f'   Média obs {br(sm["media_obs"],2)} x 183,00 | dp obs {br(sm["dp_obs"],2)} x {br(sm["dp_teor"],2)} | mín {sm["min_obs"]} máx {sm["max_obs"]} | X² (decis) = {br(sm["X2"],1)}, p = {pv(sm["p"])}',
   '   Quantis teóricos: ' + ' | '.join(f'{int(float(q)*100)}%: {v}' for q,v in sm['quantis_teor'].items()),
   '   Faixa central 50%: 155-211; 80%: 130-236; 90%: 116-250. Distribuição completa no Apêndice B.'])
disc_table('par','6.2 Quantidade de pares (pares x ímpares)')
disc_table('baixa','6.3 Quantidade de baixas (01-30) x altas (31-60)')
disc_table('ate31','6.4 Quantidade de dezenas <= 31 ("datas")')
disc_table('primo','6.5 Quantidade de primos (02 03 05 07 11 13 17 19 23 29 31 37 41 43 47 53 59)')
disc_table('fib','6.6a Fibonacci (01 02 03 05 08 13 21 34 55)')
disc_table('mult3','6.6b Múltiplos de 3')
disc_table('mult5','6.6c Múltiplos de 5')
disc_table('moldura','6.6d Moldura do volante (linhas 01-10 e 51-60 + colunas de final 1 e 0: 28 dezenas)')
disc_table('consec','6.7a Pares de dezenas consecutivas no sorteio')
disc_table('maior_seq','6.7b Maior sequência de consecutivas')
disc_table('linhas_distintas','6.8a Linhas do volante usadas (linhas: 01-10, 11-20, ..., 51-60)')
disc_table('padrao_linhas','6.8b Padrão de distribuição nas linhas (ordem decrescente)', keyfmt=lambda k: '-'.join(str(k).zfill(6)), show_mean=False)
disc_table('linha_max','6.8c Máximo de dezenas numa mesma linha')
disc_table('finais_distintos','6.8d Finais (colunas do volante) distintos')
disc_table('final_max','6.8e Máximo de dezenas com o mesmo final')
disc_table('quadrantes_distintos','6.8f Quadrantes usados (Q1 01-05/11-15/21-25, Q2 06-10/16-20/26-30, Q3 31-35/41-45/51-55, Q4 36-40/46-50/56-60)')
disc_table('quadrante_max','6.8g Máximo de dezenas num mesmo quadrante')
disc_table('gap_min','6.8h Menor distância entre dezenas vizinhas (ordenadas)')
A(h2('6.8i Amplitude, menor e maior dezena, maior distância'))
rows=[]
for nm,lab in [('amplitude','Amplitude (maior - menor)'),('menor','Menor dezena'),('maior','Maior dezena'),('gap_max','Maior distância entre vizinhas')]:
    t=RE['atributos'][nm]['total']
    rows.append([lab, br(t['media_obs'],2), br(t['media_teor'],2), br(t['dp_obs'],2), br(t['dp_teor'],2), f"{t['min_obs']}-{t['max_obs']}", pv(t['p'])])
A(table(['Atributo','Média obs','Média teor','dp obs','dp teor','Faixa obs','p (decis)'], rows))
A(['   (O p da "maior dezena" não é calculável por decis porque a distribuição é concentrada em 55-60; médias e dp batem.)'])
A(h2('6.8j Posições ordenadas (Bola1 = menor ... Bola6 = maior)'))
rows=[[f"Bola{p['pos']}", br(p['media_obs'],2), br(p['media_teor'],2), str(p['moda_teor']), br(p['X2'],1), str(p['gl']), pv(p['p'])] for p in RE['posicionais']]
A(table(['Posição','Média obs','Média teor','Moda teor','X²','gl','p'], rows))
A(['   A Bola2 dá p = 0,003, mas com ~45 testes isso não sobrevive à correção (Bonferroni: 0,003 x 45 > 0,05);',
   '   posições ordenadas são função das frequências das dezenas, já tratadas na seção 4.'])
A(h2('6.9 Filtros estruturais: por que não aumentam a chance'))
rows=[[k, br(v['pct_espaco'],3)+'%', br(v['pct_sorteios'],3)+'%', bri(v['n_sorteios'])] for k,v in RF.items()]
A(table(['Filtro','% do espaço (exato)','% dos sorteios','Sorteios'], rows))
A([' - Um filtro que mantém X% das combinações captura ~X% dos sorteios. A chance POR COMBINAÇÃO continua 1 em',
   '   50.063.860 dentro ou fora do filtro. Filtros servem para organizar/diversificar uma carteira, não para prever.',
   f' - Ex.: F1..F5 juntos mantêm {br(RF["F1..F5 combinados"]["pct_espaco"],2)}% do espaço ({bri(RF["F1..F5 combinados"]["n_combinacoes"])} combinações) e capturaram {br(RF["F1..F5 combinados"]["pct_sorteios"],2)}% dos sorteios;',
   '   quem joga só dentro do filtro perde ~57% dos sorteios possíveis e não ganha nada por combinação.'])
# ---------------- 7
A(h1('7. PARES, TRIOS E REPETIÇÕES'))
pr = RD['pares']; tr = RD['trios']
A(h2('7.1 Pares'))
A([f' - Esperado por par: {br(pr["esperado"],2)}. Observado: máximo {pr["max"]}, mínimo {pr["min"]}. Sob o acaso o máximo esperado é ~{br(RPL["par_max"]["media_nula"],1)}',
   f'   (p_placebo {pv(RPL["par_max"]["p_sup"])}) e o mínimo ~{br(RPL["par_min"]["media_nula"],1)} (p {pv(RPL["par_min"]["p_inf"])}): os pares "campeões" são exatamente o que o acaso produz.',
   ' - 15 pares mais frequentes: ' + ', '.join(f'{dz(a1)}-{dz(b1)} ({c1})' for a1,b1,c1 in pr['top']),
   ' - 10 pares menos frequentes: ' + ', '.join(f'{dz(a1)}-{dz(b1)} ({c1})' for a1,b1,c1 in pr['bottom'])])
A(h2('7.2 Trios'))
A([f' - Esperado por trio: {br(tr["esperado"],3)}. Máximo observado {tr["max"]} (sob o acaso ~{br(RPL["trio_max"]["media_nula"],1)}; p_inf {pv(RPL["trio_max"]["p_inf"])}).',
   f' - Trios com {tr["max"]} saídas ({len(_tmax_list)}): ' + ', '.join('-'.join(dz(x) for x in k) for k in _tmax_list),
   f' - Trios que nunca saíram: {bri(tr["n_trios_nunca"])} de {bri(tr["n_trios_total"])} (esperado {bri(tr["esperado_nunca"])}; p_placebo {pv(RPL["trios_nunca"]["p_sup"])}).'])
A(h2('7.3 Sobreposição entre quaisquer dois concursos (%s pares de concursos)' % bri(npairs)))
so = RD['sobreposicao']
rows=[[str(k), bri(so['obs'][str(k)]), br(so['esp'][str(k)],1)] for k in range(7)]
A(table(['Em comum','Observado','Esperado'], rows))
A([f' - Nenhuma sena se repetiu (esperado 0,10: havia ~{br((1-np.exp(-so["esp"]["6"]))*100,0)}% de chance de já ter acontecido). Excluir combinações já sorteadas',
   '   não muda a chance de nada (remove 3.093 de 50 milhões, 0,006% do espaço).',
   f' - O excesso de pares com 4 em comum ({bri(so["obs"]["4"])} vs {br(so["esp"]["4"],0)}; p_placebo {pv(RPL["ov4"]["p_sup"])}) é consequência das frequências',
   '   desiguais da era 2 (mais sobreposição quando algumas dezenas saem mais), não um sinal independente.',
   ' - Pares de concursos com 5 dezenas em comum: ' + ', '.join(f'C{x}/C{y}' for x,y in so['pares_com_5'])])
A(h2('7.4 Repetição em relação a concursos anteriores'))
rows=[]
for lag,v in RD['repeticao'].items():
    _h = [comb(6,k)*comb(54,6-k)/NALL for k in range(7)]; _M = n - int(lag)
    _esp = [_M*_h[k] for k in range(4)] + [_M*(_h[4]+_h[5]+_h[6])]   # esperado exato (hipergeométrica)
    rows.append([lag, br(v['media_obs'],4), ' '.join(str(x) for x in v['obs']), ' '.join(br(x,1) for x in _esp), pv(v['p'])])
A(table(['Defasagem','Média de repetidas','Obs (0/1/2/3/4+)','Esperado (0/1/2/3/4+)','p'], rows))
mk = RD['markov']
p1=mk['P_sai_dado_saiu']; p0=mk['P_sai_dado_nao_saiu']; n1m=mk['n_saiu']; n0m=mk['n_nao_saiu']
pp=(p1*n1m+p0*n0m)/(n1m+n0m); zmk=(p1-p0)/np.sqrt(pp*(1-pp)*(1/n1m+1/n0m))
A([f' - Markov por dezena: P(sai | saiu no concurso anterior) = {br(p1*100,2)}%; P(sai | não saiu) = {br(p0*100,2)}% (z = {br(zmk,2)}).',
   f' - Concursos que repetem 2+ dezenas do imediatamente anterior: {n_rep2(1)[0]} contra {br(n_rep2(1)[1],1)} esperados ({bri(n_rep2(1)[2])} x {br(P2MAIS*100,2)}%; p_placebo {pv(RPL["rep1_n2mais"]["p_inf"])}).',
   f'   Era 1: {n_rep2(1, era1)[0]} vs {br(n_rep2(1, era1)[1],1)} (p {pv(RPL["rep1_n2mais_era1"]["p_inf"])}); era 2: {n_rep2(1, era2)[0]} vs {br(n_rep2(1, era2)[1],1)} (p {pv(RPL["rep1_n2mais_era2"]["p_inf"])}).',
   f'   Defasagem 2: {n_rep2(2)[0]} vs {br(n_rep2(2)[1],1)}; defasagem 3: {n_rep2(3)[0]} vs {br(n_rep2(3)[1],1)} (normais).',
   '   Achado post hoc (EXPLORATÓRIO). Efeito prático: excluir as 6 do anterior ganha ~0,002 acerto/jogo.'])
# ---------------- 8
A(h1('8. QUADRO-RESUMO DOS TESTES DE ALEATORIEDADE'))
tests = []
def T(nome, est, p, conc_):
    tests.append([nome, est, pv(p) if isinstance(p,(int,float)) else p, conc_])
T('Uniformidade 60 dezenas — total', f'X²c {br(fr["X2_corrigido"],1)}', RPL['X2c_total']['p_sup'], 'desvio (vem da era 2)')
T('Uniformidade — era 1', f'X²c {br(dg["era1_C1_C1139"]["por_dezena"]["X2c"],1)}', RPL['X2c_era1']['p_sup'], 'acaso')
T('Uniformidade — era 2', f'X²c {br(dg["era2_C1140_"]["por_dezena"]["X2c"],1)}', RPL['X2c_era2']['p_sup'], 'NÃO uniforme')
T('Persistência era 2 (4 sub-blocos)', f'ρ {br(RPL["rho_era2_4blocos"]["obs"],3)}', RPL['rho_era2_4blocos']['p_sup'], 'persistente')
T('Persistência total (metades)', f'ρ {br(RD["metades"]["spearman"],3)}', RPL['rho_metades']['p_sup'], 'nenhuma')
T('Dígito da dezena — era 1 (2 globos)', f'X²c {br(dg["era1_C1_C1139"]["dezena_globo"]["X2c"],1)}', dg['era1_C1_C1139']['dezena_globo']['p'], 'acaso')
T('Dígito da unidade — era 1', f'X²c {br(dg["era1_C1_C1139"]["unidade"]["X2c"],1)}', dg['era1_C1_C1139']['unidade']['p'], 'acaso')
T('Final/cor da bola — era 2', f'X²c {br(dg["era2_C1140_"]["unidade"]["X2c"],1)}', dg['era2_C1140_']['unidade']['p'], 'acaso')
T('Linhas do volante — era 2', f'X²c {br(dg["era2_C1140_"]["linha_volante"]["X2c"],1)}', dg['era2_C1140_']['linha_volante']['p'], 'acaso')
T('Intervalos x geométrica', f'X² {br(gp["X2"],1)}', gp['p_aprox'], 'acaso')
T('Maior atraso da história', f'{gp["max_gap_global"]-1}', RPL['atraso_max_global']['p_sup'], 'acaso')
T('Duração dos ciclos', f'X² {br(cy["X2"],1)}', cy['p'], 'acaso')
T('Média dos ciclos', f'{br(cy["media_obs"],2)}', RPL['ciclo_media']['p_sup'], 'acaso')
T('Par mais frequente', f'{pr["max"]}', RPL['par_max']['p_sup'], 'acaso')
T('Trio mais frequente (baixo demais?)', f'{tr["max"]}', RPL['trio_max']['p_inf'], 'limítrofe')
T('Trios nunca sorteados', f'{tr["n_trios_nunca"]}', RPL['trios_nunca']['p_sup'], 'limítrofe')
T('Pares de concursos com 4 em comum', f'{so["obs"]["4"]}', RPL['ov4']['p_sup'], 'efeito da era 2')
T('Pares de concursos com 5 em comum', f'{so["obs"]["5"]}', RPL['ov5']['p_inf'], 'acaso')
for lag in ['1','2','3','4','5','10']:
    T(f'Repetição defasagem {lag} (distribuição)', f'X² {br(RD["repeticao"][lag]["X2"],2)}', RD['repeticao'][lag]['p'], 'acaso' if RD['repeticao'][lag]['p']>0.05 else 'limítrofe')
T('2+ repetidas do anterior', f'{int(RPL["rep1_n2mais"]["obs"])}', RPL['rep1_n2mais']['p_inf'], 'EXPLORATÓRIO')
T('Markov por dezena', f'z {br(zmk,2)}', float(2*__import__("scipy.stats",fromlist=["norm"]).norm.sf(abs(zmk))), 'acaso')
for nm in ['soma','par','baixa','ate31','primo','fib','mult3','mult5','moldura','consec','maior_seq','linhas_distintas','padrao_linhas','linha_max','finais_distintos','final_max','quadrantes_distintos','quadrante_max','gap_min','amplitude','menor','gap_max']:
    t = RE['atributos'][nm]['total']
    T(f'Atributo: {nm}', f'X² {br(t["X2"],1)}', t['p'], 'acaso' if (t['p'] is not None and t['p']>0.05) else 'limítrofe')
for p_ in RE['posicionais']:
    T(f'Posição ordenada Bola{p_["pos"]}', f'X² {br(p_["X2"],1)}', p_['p'], 'acaso' if p_['p']>0.05 else 'limítrofe (múltiplas comparações)')
for nm,v in RE['serial'].items():
    T(f'Autocorrelação (Ljung-Box 10) {nm}', f'acf1 {br(v["acf_1a10"][0],3)}', v['LB_p_10'], 'acaso')
A(table(['Teste','Estatística','p','Leitura'], tests, aligns=['l','r','r','l']))
nt = len(tests); low = [t_ for t_ in tests if t_[2] not in ('n/d',) and (t_[2]=='<0,001' or float(t_[2].replace(',','.'))<0.05)]
A([f' - Total de testes neste quadro: {nt}. Esperado com p < 0,05 só por acaso: ~{br(0.05*nt,1)}. Observado: {len(low)}.',
   '   Os que resistem a correção por múltiplas comparações são os da era 2 (uniformidade e persistência) e,',
   '   no limite, a anti-repetição do lag 1. Os demais p < 0,05 isolados são compatíveis com o acaso.'])
# ---------------- 9
A(h1('9. BACKTESTS WALK-FORWARD (FORA DA AMOSTRA)'))
VARH = 6*0.1*0.9*54/59
A([' - Em cada concurso t, a estratégia escolhe 6 dezenas usando só os concursos anteriores; mede-se o',
   '   acerto no concurso t. Baseline do acaso: 0,600 acerto/jogo.',
   f' - Período A: C501-C{last_c} ({RB["estrategias_global"]["quentes_10"]["T"]} concursos; erro-padrão {br(np.sqrt(VARH/RB["estrategias_global"]["quentes_10"]["T"]),4)}).',
   f'   Período B (era 2 com aquecimento): C1340-C{last_c} ({RB["estrategias_era2"]["quentes_10"]["T"]} concursos; erro-padrão {br(np.sqrt(VARH/RB["estrategias_era2"]["quentes_10"]["T"]),4)}).',
   ' - Empates resolvidos por sorteio fixo (semente 12345). "freq_acum_era" = mais frequentes desde o início',
   '   da era vigente (era 2 a partir do C1140).',''])
lab = {'quentes_10':'Quentes (últimos 10)','frias_10':'Frias (últimos 10)','quentes_25':'Quentes (25)','frias_25':'Frias (25)','quentes_50':'Quentes (50)','frias_50':'Frias (50)',
       'quentes_100':'Quentes (100)','frias_100':'Frias (100)','quentes_300':'Quentes (300)','frias_300':'Frias (300)','quentes_500':'Quentes (500)','frias_500':'Frias (500)',
       'atrasadas':'Mais atrasadas','menos_atrasadas':'Menos atrasadas','repete_anterior':'Repetir o concurso anterior','freq_acum_global':'Mais frequentes desde C1',
       'freq_acum_era':'Mais frequentes da era vigente','anti_freq_acum_era':'Menos frequentes da era vigente','exclui_anterior_aleatorio':'Aleatório sem as do anterior'}
rows=[]
for k in lab:
    g_=RB['estrategias_global'][k]; e_=RB['estrategias_era2'][k]
    rows.append([lab[k], br(g_['media'],4), sgn(g_['z']), str(g_['dist'][3]), br(e_['media'],4), sgn(e_['z'])])
A(table(['Estratégia (6 dezenas)','Média A','z A','Ternos A','Média B','z B'], rows))
A([f' - "Mais frequentes da era vigente" no período B por terços: ' + ' | '.join(br(x,3) for x in RB['freq_acum_era_tercos']) + ' (melhora conforme a estimativa acumula dados).',
   f'   Sem depender do desempate (média exata sobre todos os desempates possíveis): {br(BTX[0],3)} acerto/jogo, z = +{br(BTX[1],2)};',
   '   terços ' + ' | '.join(br(x,3) for x in BTX[2]) + '. A diferença para a linha da tabela é só o desempate aleatório fixo.',
   ' - Com 19 estratégias x 2 períodos, |z| ~2 isolados são esperados por acaso (quentes 10: -2,2; quentes 50: +2,4 no',
   '   período A, mas só +0,9 no B). O único sinal coerente com tudo o mais é a frequência de longo prazo da era 2.'])
A(h2('9.1 Teste primário (definido antes de rodar): log-loss do modelo de frequência encolhida'))
A([' - Modelo: p_i(t) = (saídas da dezena na era 2 até t-1 + 0,1 x α) / (concursos da era 2 até t-1 + α).',
   '   Perda = log-loss de Bernoulli somada nas 60 dezenas, comparada à uniforme (p = 0,1). Negativo = melhor.',
   ' - Placebo: o mesmo procedimento em 400 históricos uniformes simulados (sob o acaso o modelo PIORA a perda',
   '   porque estima ruído). p_placebo = fração dos placebos com perda tão baixa quanto a real.',''])
rows=[]
for k,v in RB['logloss'].items():
    rows.append([k, f"{v['delta_medio']:+.5f}".replace('.',','), f"{v['delta_total']:+.2f}".replace('.',','), f"{v['nulo_media']:+.5f}".replace('.',','), pv(v['p_placebo'])])
A(table(['Modelo','Δ por concurso','Δ total (nats)','Média nula','p_placebo'], rows))
A([f' - Primário (era_alpha2500): Δ = {br(ll["delta_medio"],5)} nats/concurso contra +{br(ll["nulo_media"],5)} esperado sob o acaso; nenhum placebo',
   '   chegou a esse valor (p < 0,0025; z ~ 3,5). Todos os 8 modelos superaram a média nula. PASSOU.',
   ' - Leitura correta: as frequências da era 2 contêm informação real sobre o futuro, mas pouca: o ganho',
   '   máximo possível com conhecimento perfeito das taxas seria ~0,01 nat por concurso.',
   f' - O α = 2.500 do teste primário (fixado antes de rodar) é próximo do α ≈ {bri(eb["alpha_equivalente"])} implícito no encolhimento da seção 4.4.'])
# ---------------- 10
A(h1('10. PRÊMIOS, ARRECADAÇÃO E COMPORTAMENTO DOS APOSTADORES'))
se_ = RP['sena']
A(h2('10.1 Ganhadores da sena e acumulações'))
A([f' - Concursos com ganhador: {se_["concursos_com_ganhador"]} de {bri(n)} ({br(se_["pct"],2)}%); total de ganhadores: {se_["total_ganhadores"]}; máximo num concurso: {se_["max_w6"]} (C{se_["max_w6_conc"]}).',
   ' - Ganhadores por concurso: ' + ' | '.join(f'{k}: {bri(v)}' for k,v in se_['dist_w6'].items()),
   f' - Sequências de acúmulo: {RP["acumulacao"]["n_sequencias"]}; duração média {br(RP["acumulacao"]["media_seq"],2)} concursos. Maiores: ' + '; '.join(f'{r[0]} (C{r[1]}-C{r[2]})' for r in RP['acumulacao']['maiores_sequencias'][:6]) + '.',
   f' - Situação atual: {RP["acumulacao"]["sequencia_atual"]} concursos sem ganhador (desde C{RP["acumulacao"]["seq_atual_desde"]}).',
   ' - % de concursos com ganhador por ano: ' + ', '.join(f'{k}: {br(v,1)}%' for k,v in RP['pct_com_ganhador_ano'].items()) + '.'])
A(h2('10.2 Maiores prêmios individuais da sena (valores nominais, sem correção pela inflação)'))
rows=[[f"C{r['concurso']}", '/'.join(reversed(str(r['data'])[:10].split('-'))), str(r['ganhadores']), brl(r['rateio'])] for r in RP['maiores_rateios_sena']]
A(table(['Concurso','Data','Ganhadores','Prêmio por ganhador'], rows))
A(h2('10.3 Arrecadação e payout'))
A([f' - Período com arrecadação: {RP["arrecadacao"]["periodo"]} ({bri(RP["arrecadacao"]["n"])} concursos). Arrecadado: {bi(RP["arrecadacao"]["total"])}. Pago em prêmios',
   f'   (sena + quina + quadra, valores brutos): {bi(RP["arrecadacao"]["premios_pagos"])} = {br(RP["arrecadacao"]["payout_pct"],1)}%.'])
rows=[[str(int(r['ano'])), bi(r['arrec']), bi(r['premios']), br(r['premios']/r['arrec']*100,1)+'%'] for r in RC['payout_ano']]
A(table(['Ano','Arrecadação','Prêmios','Payout'], rows))
A([' - O payout é praticamente constante por ano (33,3% em 2010-2015; 32,8% em 2016-2024) porque a Mega da',
   '   Virada distribui no fim do ano todo o acumulado. 2025 aparece menor porque a Virada 2025 caiu em',
   f'   01/01/2026; 2026 ainda não tem a Virada (reserva atual {mi(RC["premios_recentes"]["acum_virada_atual"])}).',
   ' - Conclusão: a cada R$ 1,00 apostado voltam ~R$ 0,33 em prêmios brutos (antes do imposto de renda).'])
A(h2('10.4 Preço implícito e número de apostas (método validado)'))
A([' - Para QUALQUER forma de escolher números, o número esperado de ganhadores da quadra é (combinações',
   '   apostadas) x P(quadra), com P(quadra) = 1/2.332,35. Logo preço ≈ P(quadra) / média(ganhadores_quadra /',
   '   arrecadação). Isso recupera o preço oficial e permite estimar quantas combinações foram apostadas.',
   ' - Preço implícito por ano: ' + ', '.join(f'{k}: {br(v,2)}' for k,v in RP['preco_implicito_ano'].items() if int(k)>=2009) + '.',
   f' - Checagem com preço oficial conhecido: antes do C2887 (R$ 5,00) -> {br(RP["preco_check"]["antes C2887 (R$5,00 oficial)"],2)}; desde o C2887 (R$ 6,00) -> {br(RP["preco_check"]["desde C2887 (R$6,00 oficial)"],2)}.',
   '   Patamares coerentes com R$ 2,00-2,50 (2009-2014), R$ 3,50 (2016-2018), R$ 4,50 (2020-2022), R$ 5,00',
   '   (2024) e R$ 6,00 (C2887 em diante). Somente o R$ 6,00/C2887 foi confirmado em fontes nesta sessão.'])
pop = RP['popularidade']
A(h2('10.5 Popularidade das dezenas entre apostadores — TABELA C'))
A([' - Medida por concurso: pop4 = (ganhadores da quadra / arrecadação) / média móvel centrada de 101 concursos.',
   f'   pop4 = 1 é um sorteio típico; >1 = dezenas muito jogadas. dp de log(pop4): {br(pop["dp_log_pop4"],3)} (variação de ~30%).',
   ' - Modelo: log(pop4) = soma de um peso por dezena sorteada (+ padrões). Pesos -> multiplicador por dezena.',
   f' - Validação: R² dentro da amostra {br(pop["R2_in"],3)}; fora da amostra (ajuste nos concursos pares, teste nos ímpares)',
   f'   {br(pop["R2_oos_par_impar"],3)}; temporal (1ª metade -> 2ª) {br(pop["R2_oos_temporal"],3)}; com padrões {br(pop["R2_modelo2_in"],3)} / {br(pop["R2_modelo2_oos_par_impar"],3)}. Pesos estimados em metades',
   f'   independentes concordam: ρ = {br(pop["spearman_betas_par_impar"],3)} (par/ímpar) e {br(pop["spearman_betas_metades"],3)} (temporal). VALIDADA.',''])
rows=[]
order_pop = sorted(range(1,61), key=lambda d: -POP[d]); rank = {d: i+1 for i,d in enumerate(order_pop)}
for d in range(1,61):
    rows.append([dz(d), br(POP[d],3), str(rank[d])])
half = 30
rows2 = [rows[i] + ['  '] + rows[i+half] for i in range(half)]
A(table(['Dez','Mult','Rank','','Dez','Mult','Rank'], rows2, aligns=['l','r','r','l','l','r','r']))
A([' - 15 mais populares: ' + ', '.join(f'{dz(d)} ({br(POP[d],2)})' for d in order_pop[:15]),
   ' - 15 menos populares: ' + ', '.join(f'{dz(d)} ({br(POP[d],2)})' for d in order_pop[::-1][:15]),
   ' - Grupos: ' + ' | '.join(f'{k}: {br(v,3)}' for k,v in pop['grupos'].items()),
   ' - Padrões (efeito multiplicativo sobre pop4, controlando as dezenas):'])
for k,v in pop['padroes'].items():
    A([f'     {k}: x{br(v["mult"],3)} por unidade (z = {br(v["z"],1)})'])
A(['   Leitura: sequências (consecutivas) e várias dezenas com o mesmo final são EVITADAS pelos apostadores;',
   '   várias dezenas na mesma linha e jogos só com "datas" (todas <= 31) são PROCURADOS.',
   '', ' - Popularidade do sorteio x ganhadores da sena (esperado = combinações apostadas / 50.063.860):'])
rows=[[str(int(q['dec'])+1), br(q['pop4_med'],2), str(int(q['w6_tot'])), br(q['exp6'],1), br(q['w6_sobre_esperado'],2)+'x', str(int(q['n']))] for q in pop['quintis']]
A(table(['Quintil pop4','pop4 mediano','Ganhadores sena','Esperado (uniforme)','Obs/Esp','Concursos'], rows))
A([f' - Ajuste: ganhadores da sena ~ Poisson(apostas x P(sena) x pop4^γ), γ = {br(pop["gamma_sena"],2)} (a popularidade de 6 dezenas é',
   '   mais extrema que a de 4). Total de ganhadores observado no período: %d; esperado sob escolha uniforme: %s.' % (pop['ganhadores_obs_total'], br(pop['esperado_uniforme_total'],1)),
   ' - Sorteios mais populares: ' + '; '.join(f'C{s["concurso"]} {dzs(s["dezenas"])} (pop4 {br(s["pop4"],2)}, sena {s["w6"]})' for s in pop['sorteios_mais_populares'][:5]),
   ' - Sorteios menos populares: ' + '; '.join(f'C{s["concurso"]} {dzs(s["dezenas"])} (pop4 {br(s["pop4"],2)}, sena {s["w6"]})' for s in pop['sorteios_menos_populares'][:5]),
   '', ' - Popularidade prevista no espaço completo (modelo com padrões), multiplicador típico = 1:'])
A(table(['Percentil','pop4 (quadra)','pop6 ≈ pop4^γ (sena)'], [[str(int(float(q)*100))+'%', br(v,3), br(RC['pop6_percentis'][q],3)] for q,v in RC['pop4_percentis'].items()]))
A([' - Exemplos (percentil de popularidade entre as 50 milhões de combinações):'])
for k,v in RC['exemplos_pop'].items():
    A([f'     {k}: pop4 {br(v["pop4"],2)}, pop6 ~{br(v["pop6"],2)}, percentil {br(v["percentil"]*100,1)}%'])
A([f' - Combinação mais popular segundo o modelo: {dzs(RC["comb_mais_popular"]["dezenas"])}; menos popular: {dzs(RC["comb_menos_popular"]["dezenas"])}',
   '   (extremos de padrão são extrapolação: o modelo é confiável na faixa central, percentis 5%-95%).'])
A(h2('10.6 Mega da Virada (sorteios especiais de 31/12; C2955 = 01/01/2026)'))
rows=[[f"C{v['concurso']}", v['data'][:4], dzs(v['dezenas']), str(v['ganhadores']), br(v['esperado_unif'],1), br(v['pop4'],2), mi(v['rateio']), bi(v['arrecadacao'])] for v in RP['virada']]
A(table(['Concurso','Ano','Dezenas','Ganhadores','Esperado','pop4','Prêmio/ganhador','Arrecadação'], rows))
A([' - "Esperado" = combinações apostadas estimadas / 50.063.860 (se todos escolhessem ao acaso).',
   ' - 2017 e 2018: dezenas populares (pop4 1,67 e 2,70) -> 17 e 52 ganhadores; 2009: impopulares (0,59) -> 2.'])
A(h2('10.7 Valor esperado e partilha do prêmio (onde está a única alavanca real)'))
pr_ = RC['premios_recentes']
Nreg = pr_['arrec_mediana']/6.0; lam_reg = Nreg/NALL
def share(mu): return (1-exp(-mu))/mu if mu>0 else 1.0
J_ = pr_['estimativa_prox']
ev4 = (1/2332.348474)*pr_['r4_mediana']; ev5 = (6*54/NALL)*pr_['r5_mediana']
lam_v = RP['virada'][-1]['apostas_estimadas']/NALL
A([' - Partilha: se você acerta a sena e K outros também, recebe 1/(1+K). Com K ~ Poisson(μ), o fator esperado é',
   '   E[1/(1+K)] = (1 - e^(-μ))/μ, com μ = (combinações apostadas / 50.063.860) x pop6 da sua combinação.',
   f' - Concurso regular típico (arrecadação mediana recente {mi(pr_["arrec_mediana"])} -> ~{br(Nreg/1e6,1)} milhões de combinações; μ base = {br(lam_reg,3)}):',
   f'   valor esperado de um jogo de R$ 6,00 com sena estimada de {mi(J_)}: quadra ~{brl(ev4)}, quina ~{brl(ev5)},',
   f'   sena ~{brl(J_/NALL*share(lam_reg))} (pop6 = 1). Total ~{brl(ev4+ev5+J_/NALL*share(lam_reg))} por R$ 6,00, antes do IR. Negativo.',
   f' - Mega da Virada (2025: ~{br(RP["virada"][-1]["apostas_estimadas"]/1e6,0)} milhões de combinações; μ base ≈ {br(lam_v,1)}). Fator de partilha esperado:'])
rows=[]
for q in ['0.01','0.05','0.25','0.5','0.75','0.95','0.99']:
    p6 = RC['pop6_percentis'][q]; mu_ = lam_v*p6
    rows.append([str(int(float(q)*100))+'%', br(p6,3), br(mu_,2), br(share(mu_),3), br(share(mu_)/share(lam_v*RC['pop6_percentis']['0.5']),2)+'x'])
A(table(['Percentil de popularidade','pop6','μ (co-ganhadores esperados)','E[1/(1+K)]','vs. mediana'], rows))
A(['   Na Virada, uma combinação entre as 5% menos populares recebe em média ~2x a fração do prêmio de uma',
   '   combinação mediana e ~4x a de uma entre as 5% mais populares. A CHANCE de acertar é a mesma.',
   ' - Em concursos regulares (μ pequeno) o efeito é menor, mas cresce com o acúmulo (mais apostas).'])
A(h2('10.8 Onde saíram os prêmios (entradas de cidade/UF em concursos com ganhador da sena)'))
A(['   ' + ', '.join(f'{k}: {v}' for k,v in list(RP['ufs_entradas'].items())[:20]),
   '   (Cidade com vários ganhadores conta uma vez; 23 concursos antigos sem UF na coluna. Canal eletrônico por',
   '   ano: ' + ', '.join(f'{k}: {v}' for k,v in RP['canal_eletronico_por_ano'].items()) + '.)'])
# ---------------- 11
A(h1('11. REGISTRO DE HIPÓTESES — MEGA-SENA (estado em C%d)' % last_c))
H = [
 ('MS-H01','Viés de frequência persistente na era do globo único (C1140+)','VALIDADA (retrospectiva)',
  [f'X²c era 2 = {br(dg["era2_C1140_"]["por_dezena"]["X2c"],1)} (p_placebo {pv(RPL["X2c_era2"]["p_sup"])}); persistência entre 4 sub-blocos ρ = {br(RPL["rho_era2_4blocos"]["obs"],3)} (p {pv(RPL["rho_era2_4blocos"]["p_sup"])});',
   f'walk-forward log-loss Δ = {br(ll["delta_medio"],5)} vs nulo +{br(ll["nulo_media"],5)} (p < 0,0025); dezena 10 z = +{br(z2[9],2)} positiva nos 4 sub-blocos.',
   'Refutaria: a persistência sumir nos próximos ~1.000 concursos (teste pré-registrado em 12.4).',
   'Ressalva: retrospectiva; 1º sub-bloco (2009-2014) não acompanha; pode sumir com troca de bolas.']),
 ('MS-H02','Usar a probabilidade encolhida da era 2 como peso melhora acertos por jogo','PROMISSORA',
  [f'Top-6 da era (walk-forward C1340+): {br(bt["media"],3)} vs 0,600 (z = +{br(bt["z"],2)}); terços {" / ".join(br(x,3) for x in RB["freq_acum_era_tercos"])}.',
   f'Sem depender do desempate: {br(BTX[0],3)} (z = +{br(BTX[1],2)}); terços {" / ".join(br(x,3) for x in BTX[2])}.',
   'Ganho esperado hoje: ~+0,03 a +0,05 acerto/jogo. Não muda o valor esperado negativo da aposta.',
   'Próximo passo: acompanhar prospectivamente com controle aleatório do mesmo tamanho.']),
 ('MS-H03','Viés por dígito na era dos dois globos (dezena 0-5 / unidade 0-9)','REJEITADA',
  [f'Era 1: dígito da dezena p = {pv(dg["era1_C1_C1139"]["dezena_globo"]["p"])}; dígito da unidade p = {pv(dg["era1_C1_C1139"]["unidade"]["p"])}; uniformidade por dezena p = {pv(dg["era1_C1_C1139"]["por_dezena"]["p"])}.']),
 ('MS-H04','Viés por cor/final da bola na era do globo único','REJEITADA',
  [f'Era 2, grupos por algarismo final: p = {pv(dg["era2_C1140_"]["unidade"]["p"])}. O viés da era 2 é por dezena, não por cor.']),
 ('MS-H05','Dezenas quentes de curto prazo (últimos 10-500) saem mais','REJEITADA',
  ['Sinais inconsistentes: quentes 10 z = %s; 25 z = %s; 50 z = %s; 100 z = %s; 300 z = %s; 500 z = %s (período A).' % tuple(sgn(RB['estrategias_global'][f'quentes_{k}']['z']) for k in [10,25,50,100,300,500]),
   'O pouco de ganho das janelas 50-100 é o viés de longo prazo (MS-H01) medido com mais ruído.']),
 ('MS-H06','Frias / atrasadas tendem a sair ("compensação")','REJEITADA',
  [f'Mais atrasadas: {br(RB["estrategias_global"]["atrasadas"]["media"],3)} (z = {sgn(RB["estrategias_global"]["atrasadas"]["z"])}); intervalos seguem a geométrica (p = {pv(gp["p_aprox"])}); frias 10-500 sem ganho.']),
 ('MS-H07','Dezenas faltantes no ciclo saem mais','REJEITADA',
  [f'{br(RCY["P_sai_faltante"]*100,2)}% vs {br(RCY["P_sai_ja_saiu"]*100,2)}% (z = {sgn(RCY["z_faltante_vs_10pct"])}); com 1-3 faltando, {br(RCY["por_qtd_faltantes"]["1-3"]["taxa"]*100,2)}%. Ciclos têm a duração do acaso.']),
 ('MS-H08','Dezenas do concurso anterior tendem a repetir','REJEITADA',
  [f'Repetir o anterior: {br(RB["estrategias_global"]["repete_anterior"]["media"],3)} acerto/jogo (z = {sgn(RB["estrategias_global"]["repete_anterior"]["z"])}); P(sai | saiu antes) = {br(p1*100,2)}%.']),
 ('MS-H09','Anti-repetição: o concurso seguinte evita 2+ dezenas do anterior','EXPLORATÓRIA',
  [f'{int(RPL["rep1_n2mais"]["obs"])} vs {br(RPL["rep1_n2mais"]["media_nula"],1)} (p_placebo {pv(RPL["rep1_n2mais"]["p_inf"])}); era 1 p {pv(RPL["rep1_n2mais_era1"]["p_inf"])}, era 2 p {pv(RPL["rep1_n2mais_era2"]["p_inf"])}; defasagens 2 e 3 normais.',
   'Achado post hoc; sem mecanismo conhecido; efeito prático ~0,002 acerto/jogo. Acompanhar (12.4).']),
 ('MS-H10','Atributos estruturais (soma, pares, baixas, linhas, colunas, primos, consecutivos, moldura...) fogem do acaso','REJEITADA',
  ['Todos batem com a teoria exata; os poucos p < 0,05 (múltiplos de 3, Bola2) não sobrevivem à correção.',
   'Filtros acertam na proporção do espaço que mantêm (seção 6.9).']),
 ('MS-H11','Dependência serial de atributos (soma, pares, baixas...)','REJEITADA',
  ['Ljung-Box (10 defasagens) p entre %s e %s; autocorrelações < 0,035.' % (pv(min(v['LB_p_10'] for v in RE['serial'].values())), pv(max(v['LB_p_10'] for v in RE['serial'].values())))]),
 ('MS-H12','Pares/trios "amigos" que saem juntos mais que o acaso','REJEITADA',
  [f'Par máximo {pr["max"]} (acaso ~{br(RPL["par_max"]["media_nula"],1)}); trio máximo {tr["max"]} (acaso ~{br(RPL["trio_max"]["media_nula"],1)}).']),
 ('MS-H13','Excluir combinações já sorteadas melhora a chance','REJEITADA (matemática)',
  ['Cada combinação tem a mesma chance em todo concurso; nunca houve sena repetida (esperado 0,10).']),
 ('MS-H14','A popularidade das dezenas entre apostadores é estável e previsível','VALIDADA',
  [f'R² fora da amostra {br(pop["R2_oos_par_impar"],2)} (par/ímpar) e {br(pop["R2_oos_temporal"],2)} (temporal); pesos replicam ρ = {br(pop["spearman_betas_par_impar"],2)}.']),
 ('MS-H15','Combinações impopulares aumentam o valor esperado do prêmio (não a chance)','VALIDADA (mecanismo)',
  [f'Quintil mais popular: {br(pop["quintis"][-1]["w6_sobre_esperado"],2)}x os ganhadores de sena esperados; menos popular: {br(pop["quintis"][0]["w6_sobre_esperado"],2)}x; γ = {br(pop["gamma_sena"],2)}.',
   'Efeito grande quando há muitas apostas (Virada, acumulados altos).']),
 ('MS-H16','Preço implícito via quadra mede o volume de apostas','VALIDADA (método)',
  ['Reproduz R$ 5,00 e R$ 6,00 oficiais com erro ~5%%; ganhadores de sena observados = %d vs %s esperados.' % (pop['ganhadores_obs_total'], br(pop['esperado_uniforme_total'],1))]),
 ('MS-H17','Mega da Virada tem dezenas "diferentes"','INCONCLUSIVA',
  ['Só 17 sorteios; mesmo mecanismo físico. O que muda é o volume e o perfil dos apostadores (mais populares).']),
]
for cod, enunc, status, ev in H:
    A(['', f'[{cod}] {enunc}', f'   STATUS: {status}'] + [f'   - {x}' for x in ev])
# ---------------- 12
A(h1('12. DIRETRIZES PARA O PROJETO'))
A(h2('12.1 O que a evidência sustenta e o que não sustenta'))
A([' SUSTENTA: (a) o sorteio é praticamente uniforme e sem memória; (b) na era 2 há um viés pequeno e',
   ' persistente por dezena; (c) os apostadores são previsíveis, e isso define quanto se divide o prêmio;',
   ' (d) o payout é ~33%: apostar tem valor esperado fortemente negativo em qualquer estratégia.',
   ' NÃO SUSTENTA: atrasos, ciclos, quentes/frias de curto prazo, repetição, pares/trios "amigos",',
   ' filtros estruturais como previsão, "fechamentos" como forma de aumentar a chance por real gasto.'])
A(h2('12.2 Como montar jogos com base em evidência (ordem de prioridade)'))
A([' 1. Orçamento e cobertura: a chance de sena cresce linearmente com o nº de combinações DISTINTAS; jogos',
   '    com pouca sobreposição maximizam a chance de ao menos uma quadra/quina no conjunto.',
   ' 2. Valor: preferir combinações impopulares (Tabela C; padrão de referência: percentil de popularidade',
   '    <= 25%), evitando muitas dezenas 01-12, jogos só com dezenas <= 31 e padrões famosos. Na Virada, isso',
   '    pode dobrar a fração esperada do prêmio.',
   ' 3. Peso leve de frequência da era 2 (P_enc da Tabela A) apenas como desempate entre dezenas de',
   '    popularidade parecida. Cruzamento frequência x impopularidade (índice = (P_enc/10%) / Pop):'])
fx = RC['frequencia_x_popularidade']
A(['      Melhores: ' + ', '.join(f'{dz(r["dezena"])} ({br(r["indice_valor"],2)})' for r in fx[:12]),
   '      Piores: ' + ', '.join(f'{dz(r["dezena"])} ({br(r["indice_valor"],2)})' for r in fx[::-1][:10]),
   ' 4. Portão de exposição (lição do projeto Lotofácil): nenhuma dezena em mais de ~70% dos jogos sem motivo',
   '    escrito; conferir overlap máximo entre jogos e a cobertura antes de entregar.',
   ' 5. Filtros estruturais: neutros em chance; use só para diversificar a forma dos jogos, nunca como previsão.',
   ' 6. Todo conjunto apostado ganha um controle aleatório do mesmo tamanho, gerado antes do sorteio.'])
A(h2('12.3 Rotina a cada concurso novo'))
A([' 1. Conferir a planilha (último concurso, data, 6 dezenas distintas, ordem crescente).',
   ' 2. Atualizar contagens da era 2 e recalcular P_enc (fórmula 4.4). Atualizar atrasos e ciclo (descritivo).',
   ' 3. Se houver arrecadação e ganhadores da quadra: atualizar pop4 do concurso e, a cada ~100 concursos, os',
   '    pesos de popularidade.',
   ' 4. Pós-mortem: acertos de cada jogo vs 0,600 e vs o esperado pelas P_enc; comparar com o controle aleatório.',
   ' 5. Registrar nos testes pré-registrados (12.4) e mudar status de hipótese só pela regra de decisão.'])
A(h2('12.4 Pré-registro prospectivo (a partir do C%d)' % (last_c+1)))
top10 = sorted(range(1,61), key=lambda d: -EB[d]['p_encolhida'])[:10]
esp_top10 = sum(EB[d]['p_encolhida'] for d in top10)
_s0 = (6*(10/60)*(50/60)*(54/59))**0.5   # dp de dezenas P10 por sorteio sob H0 (hipergeométrica): raiz(0,7627)
def _pw(N_, frac=1.0):
    return float(_norm.cdf((esp_top10-1)*frac*N_**0.5/_s0 - 1.6449))
pre = [f'PRÉ-REGISTRO MS-PR01 — criado em 03/12/2026 com dados até o C{last_c}.',
       f'Lista fixa P10 (10 maiores P_enc da era 2): {dzs(sorted(top10))}.',
       f'H0: cada sorteio contém em média 1,000 dezena da P10 (variância 0,7627 por sorteio). MS-H01 prevê ~{br(esp_top10,3)}.',
       'Estatística: z = (soma das dezenas P10 sorteadas - 1,000 x N) / raiz(0,7627 x N), N = concursos desde o C%d.' % (last_c+1),
       'Checkpoints: N = 250, 500, 1.000. Sucesso (confirmação) se z >= 1,645 em N = 1.000; rejeição se z <= 0.',
       'Poder (aprox. normal, 5% unilateral), se o efeito estimado se mantiver: ' + ', '.join(f'~{br(_pw(N_)*100,0)}% em N = {bri(N_)}' for N_ in (250,500)) + ',',
       f'~{br(_pw(1000)*100,0)}% em N = 1.000; se o efeito real for a metade: ~{br(_pw(1000,0.5)*100,0)}% em N = 1.000 (a confirmação leva anos).',
       f'PRÉ-REGISTRO MS-PR02: proporção de concursos com 2+ dezenas repetidas do anterior; H0 = {br(P2MAIS*100,2)}% (exato);',
       f'MS-H09 prevê ~{br(n_rep2(1)[0]/n_rep2(1)[2]*100,1)}%. Avaliar em N = 1.000 com teste binomial unilateral.']
sha = hashlib.sha256('\n'.join(pre).encode('utf-8')).hexdigest()
A(['   ' + x for x in pre] + [f'   SHA-256 das {len(pre)} linhas acima (sem o recuo de 3 espaços; UTF-8; unidas por \\n, sem \\n final):', f'   {sha}'])
A(h2('12.5 O que nunca fazer'))
A([' - Prometer acerto, "sentir" padrão, chamar hipótese de validada sem teste fora da amostra.',
   ' - Explicar o resultado depois para proteger o método; cada concurso é evidência, nenhum decide sozinho.',
   ' - Concentrar as mesmas dezenas em todos os jogos sem critério escrito.',
   ' - Confundir "saiu mais" com "vai sair mais" fora da era 2, ou "atrasada" com "devida".'])
# ---------------- 13
A(h1('13. LIMITAÇÕES E NOTAS METODOLÓGICAS'))
A([' - A informação dos dois globos até 2009 vem de reportagens (não confirmada em fonte oficial nesta sessão).',
   ' - Viés de equipamento pode mudar a qualquer momento (troca de bolas/globo); o MS-H01 é retrospectivo.',
   ' - Popularidade estimada a partir de ganhadores da quadra e arrecadação: inclui bolões e apostas com mais',
   '   dezenas; supõe que a Caixa conta cada prêmio; validada pelo preço implícito (±5%). Só C1077 em diante.',
   ' - Valores em reais nominais (sem inflação). Prêmios brutos (antes do imposto de renda).',
   ' - A planilha não traz a ordem de extração das bolas; análises por "posição" usam a ordem crescente.',
   ' - Comparações múltiplas: ~90 testes no total; p < 0,05 isolados devem ser lidos com isso em mente.',
   ' - Nada aqui prevê um sorteio específico. A chance da sena por combinação continua ~1 em 50 milhões.'])
# ---------------- Apêndices
A(h1('APÊNDICE A — HISTÓRICO COMPLETO (concurso;data;dezenas em ordem crescente;ganhadores da sena)'))
for r in df.itertuples():
    a(f"{r.concurso:04d};{r.data.strftime('%d/%m/%Y')};{' '.join(f'{getattr(r, f'd{i}'):02d}' for i in range(1,7))};{r.w6}")
A(h1('APÊNDICE B — DISTRIBUIÇÕES TEÓRICAS EXATAS (contagens nas 50.063.860 combinações)'))
A(h2('B.1 Soma das 6 dezenas (agrupada de 5 em 5; acumulado)'))
th = {int(k):v for k,v in TH['soma'].items()}; acc=0; rows=[]
for lo in range(21, 346, 5):
    c_ = sum(th.get(k,0) for k in range(lo, lo+5)); acc += c_
    rows.append([f'{lo}-{lo+4}', bri(c_), br(c_/NALL*100,4)+'%', br(acc/NALL*100,3)+'%'])
A(table(['Soma','Combinações','%','% acumulado'], rows))
for nm, title in [('par','B.2 Pares'),('baixa','B.3 Baixas (01-30)'),('ate31','B.4 Dezenas <= 31'),('primo','B.5 Primos'),('consec','B.6 Pares consecutivos'),
                  ('linhas_distintas','B.7 Linhas distintas'),('finais_distintos','B.8 Finais distintos'),('moldura','B.9 Moldura'),('mult3','B.10 Múltiplos de 3'),('mult5','B.11 Múltiplos de 5'),('fib','B.12 Fibonacci')]:
    A(h2(title)); d_ = {int(k):v for k,v in TH[nm].items()}
    A(table(['Valor','Combinações','%'], [[str(k), bri(d_[k]), br(d_[k]/NALL*100,4)+'%'] for k in sorted(d_)]))
A(h2('B.13 Amplitude (maior - menor)'))
d_ = {int(k):v for k,v in TH['amplitude'].items()}
A(table(['Amplitude','Combinações','%'], [[str(k), bri(d_[k]), br(d_[k]/NALL*100,4)+'%'] for k in sorted(d_)]))
A(h1('APÊNDICE C — REPRODUTIBILIDADE'))
A([' - Leitura: pandas/openpyxl; conversão "R$1.234,56" -> número; datas dd/mm/aaaa.',
   ' - Espaço exato: as 50.063.860 combinações enumeradas (itertools + numpy) e atributos vetorizados.',
   ' - Uniformidade: X² de Pearson dividido por 54/59 (amostragem sem reposição) -> qui-quadrado(59).',
   ' - Placebo: 2.000 históricos uniformes (sementes 1000-2999) para todas as estatísticas da seção 8;',
   '   400 históricos (sementes 5000-5399) para o log-loss walk-forward.',
   ' - Backtests: escolha só com dados anteriores; desempate aleatório fixo (semente 12345); aleatório sem as',
   '   do anterior (semente 777).',
   ' - Empirical Bayes: τ² = [média de (O_i/m - 0,1)² - 0,09/m] / (1 - 1/m); w = τ²/(τ² + 0,09/m);',
   '   P_enc = 0,1 + w (O_i/m - 0,1); P(>10%) pela posterior normal com variância w x 0,09/m.',
   ' - Popularidade: OLS de log(pop4) em 60 indicadoras (+ consecutivos, máx. na mesma linha, máx. mesmo final,',
   '   todas <= 31); validação par/ímpar e temporal; γ por máxima verossimilhança Poisson.',
   f' - Auditoria independente: um segundo programa (auditoria.py), escrito separadamente, relê a planilha com',
   f'   openpyxl e confere {AUD_TOT} itens deste arquivo: histórico completo (Apêndice A), Tabelas A, B e C, rankings,',
   '   X², Empirical Bayes, ciclos (observados e cadeia de Markov exata), constantes da seção 3, pares, trios,',
   '   sobreposições e repetições (com esperados exatos), tabelas 6.2 a 6.7b, Apêndice B por fórmulas fechadas,',
   '   prêmios, payout, preço implícito, Mega da Virada, UFs, persistência (Spearman), backtest do top-6 da era,',
   f'   R² e pesos do modelo de popularidade e o pré-registro (hash, lista P10, poder). Resultado: {AUD_OK} de {AUD_TOT} conferem.',
   '   Não recalculados por um segundo programa: placebos Monte Carlo, log-loss walk-forward, demais estratégias',
   '   da seção 9 e projeções de popularidade/partilha (10.5 a 10.7); são reproduzíveis pelos scripts originais.',
   '', 'FIM DO DOCUMENTO.'])
import re as _re, textwrap as _tw
_PROT = set('   ' + x for x in pre)
def _wrap(lines, limit=120, width=108):
    out = []
    for ln in lines:
        if ln in _PROT:
            out.append(ln); continue
        if not _re.search(r'\S {2,}\S', ln.lstrip(' ')):     # fora de tabelas: "p = <0,001" -> "p < 0,001"
            ln = ln.replace('= <0,001', '< 0,001').replace(' <0,001', ' < 0,001')
        if len(ln) <= limit:
            out.append(ln); continue
        body = ln.lstrip(' '); lead = len(ln) - len(body)
        if _re.search(r'\S {2,}\S', body):          # linha de tabela: não quebrar
            out.append(ln); continue
        m = _re.match(r'(- |\d+\. )', body)
        if m: cont = len(m.group(1))
        else:
            m2 = _re.match(r'([A-Za-zÀ-ú][^:]{0,40}: )', body)
            rest = body[len(m2.group(1)):] if m2 else ''
            lista = rest.count(', ') + rest.count(' | ') + rest.count('; ') >= 4
            cont = len(m2.group(1)) if (m2 and len(m2.group(1)) <= 30 and lista) else 0
        NB = '\u00a0'   # espaço não separável: mantém juntos "2004: 102", "10 (365)", "(z: -1,8/...)", "0 = 51,5%"
        b2 = _re.sub(r'(\S): (?=[\d+\-])', lambda mm: mm.group(1)+':'+NB, body)
        b2 = _re.sub(r'(\d) \(', lambda mm: mm.group(1)+NB+'(', b2)
        b2 = b2.replace(' = ', NB+'='+NB)
        parts = _tw.wrap(b2, width=width-lead, subsequent_indent=' '*cont, break_long_words=False, break_on_hyphens=False)
        out.extend((' '*lead + x).replace(NB, ' ') for x in parts)
    return out
L = _wrap(L)
os.makedirs(os.path.dirname(OUTFILE), exist_ok=True)
open(OUTFILE,'w',encoding='utf-8').write('\n'.join(L)+'\n')
print("linhas:", len(L), "bytes:", os.path.getsize(OUTFILE), "sha:", sha)
