# -*- coding: utf-8 -*-
"""Auditoria independente da base de conhecimento da Mega-Sena.

Relê a planilha direto com openpyxl (sem pandas e sem reaproveitar nenhuma função da análise),
recalcula os números principais por outro caminho (Python puro, contagens, fórmulas fechadas) e
confere com o que está escrito no TXT. Uso:
    python3 -I auditoria.py planilha.xlsx base.txt relatorio.txt
"""
import sys, re, math, hashlib, datetime, statistics
from itertools import combinations
from collections import Counter
from math import comb
import openpyxl

XLSX, TXT, OUT = sys.argv[1:4]
RES = []
def chk(nome, ok, det=''):
    RES.append((bool(ok), nome, det))

# ------------------------------------------------------------------ leitura independente
def money(v):
    if v is None: return 0.0
    if isinstance(v, (int, float)): return float(v)
    t = str(v).replace('R$', '').strip()
    return float(t.replace('.', '').replace(',', '.')) if t else 0.0

wb = openpyxl.load_workbook(XLSX, data_only=True)  # modo completo: a planilha declara dimensão A1
ws = wb['MEGA SENA']
it = ws.iter_rows(values_only=True); next(it)
G = []
for r in it:
    if r[0] is None: continue
    G.append(dict(c=int(r[0]), d=datetime.datetime.strptime(str(r[1]).strip(), '%d/%m/%Y').date(),
                  raw=[int(x) for x in r[2:8]], w6=int(r[8]), cid=r[9], r6=money(r[10]), w5=int(r[11]),
                  r5=money(r[12]), w4=int(r[13]), r4=money(r[14]), acum=money(r[15]), arr=money(r[16])))
n = len(G)
for g in G:
    g['s'] = sorted(g['raw']); g['set'] = frozenset(g['raw'])
    g['mask'] = sum(1 << (x - 1) for x in g['raw'])
NALL = comb(60, 6)

TL = open(TXT, encoding='utf-8').read().split('\n')
def pbr(s):
    return float(s.strip().replace('%', '').replace('.', '').replace(',', '.').replace('+', ''))
def fbr(x, d):
    s = f'{x:,.{d}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')
def find(pat, start=0):
    rx = re.compile(pat)
    for i in range(start, len(TL)):
        if rx.search(TL[i]): return i
    raise KeyError(pat)
def para(i):
    """Linha i + continuações (listas quebradas em várias linhas)."""
    s = TL[i]; j = i + 1
    while j < len(TL) and TL[j].startswith('   ') and TL[j].strip() and not TL[j].lstrip().startswith('- ') \
            and re.match(r'\s+(\d|C\d|[A-Z]{2}:|CANAL|k=)', TL[j]):
        s += ' ' + TL[j].strip(); j += 1
    return s
def table_rows(header_pat, start=0):
    i = find(header_pat, start); rows = []
    ncol = len(re.split(r'\s{2,}', TL[i].strip()))
    j = i + 2
    while j < len(TL) and TL[j].strip() and not TL[j].lstrip().startswith('- '):
        a = re.split(r'\s{2,}', TL[j].strip())
        if len(a) != ncol: break
        rows.append(a); j += 1
    return rows

# ------------------------------------------------------------------ 1. integridade
chk('concursos contíguos 1..n', [g['c'] for g in G] == list(range(1, n + 1)), f'n = {n}')
chk('datas estritamente crescentes', all(G[i]['d'] > G[i - 1]['d'] for i in range(1, n)))
chk('6 dezenas distintas entre 1 e 60', all(len(g['set']) == 6 and min(g['raw']) >= 1 and max(g['raw']) <= 60 for g in G))
chk('bolas em ordem crescente na planilha (100%)', all(g['raw'] == g['s'] for g in G))
hd = f'#  Concursos 1 a {n} ({G[0]["d"]:%d/%m/%Y} a {G[-1]["d"]:%d/%m/%Y}) — {fbr(n,0)} sorteios, {fbr(6*n,0)} dezenas sorteadas'
chk('cabeçalho (período e totais)', hd in TL, hd)

# ------------------------------------------------------------------ 2. apêndice A
rx = re.compile(r'^(\d{4});(\d\d/\d\d/\d{4});((?:\d\d ){5}\d\d);(\d+)$')
ap = [rx.match(l) for l in TL]; ap = [m for m in ap if m]
bad = []
for m, g in zip(ap, G):
    exp = (f'{g["c"]:04d}', f'{g["d"]:%d/%m/%Y}', ' '.join(f'{x:02d}' for x in g['s']), str(g['w6']))
    if m.groups() != exp: bad.append(m.group(1))
chk('Apêndice A: todas as linhas conferem com a planilha', len(ap) == n and not bad, f'{len(ap)} linhas; divergentes: {bad[:5]}')

# ------------------------------------------------------------------ 3. frequências, z, X², Empirical Bayes
O = Counter(); O1 = Counter(); O2 = Counter()
for g in G:
    for x in g['raw']:
        O[x] += 1
        (O1 if g['c'] <= 1139 else O2)[x] += 1
n1 = sum(1 for g in G if g['c'] <= 1139); n2 = n - n1
z = lambda o, m: (o - 0.1 * m) / math.sqrt(0.09 * m)
m = n2; f = {d: O2[d] / m for d in range(1, 61)}
V0 = sum((f[d] - 0.1) ** 2 for d in f) / 60
tau2 = max((V0 - 0.09 / m) / (1 - 1 / m), 0.0); w = tau2 / (tau2 + 0.09 / m)
Penc = {d: 0.1 + w * (f[d] - 0.1) for d in f}
psd = math.sqrt(w * 0.09 / m)
Pgt = {d: 0.5 * (1 + math.erf((Penc[d] - 0.1) / psd / math.sqrt(2))) for d in f}
rows = table_rows(r'^Dez  Total  z total')
erros = []
for r in rows:
    d = int(r[0])
    exp = [f'{d:02d}', str(O[d]), ('+' if z(O[d], n) >= 0 else '') + fbr(z(O[d], n), 2), str(O1[d]), str(O2[d]),
           ('+' if z(O2[d], n2) >= 0 else '') + fbr(z(O2[d], n2), 2), fbr(Penc[d] * 100, 2) + '%']
    if r[:7] != exp: erros.append((d, r[:7], exp))
    if abs(pbr(r[7]) - Pgt[d]) > 0.0015: erros.append((d, 'P>10%', r[7], round(Pgt[d], 4)))
chk('Tabela A: total, eras, z, P_enc e P(>10%) das 60 dezenas', len(rows) == 60 and not erros, f'{erros[:4]}')
chk('τ e w do Empirical Bayes (4.4)', any(f'τ = {fbr(math.sqrt(tau2)*100,2)} ponto percentual' in l for l in TL)
    and any(f'w = {fbr(w,3)}' in l for l in TL), f'τ = {math.sqrt(tau2):.5f}, w = {w:.3f}')
from scipy.stats import chi2, norm
def x2c(cnt, mm):
    e = 0.1 * mm; x = sum((cnt[d] - e) ** 2 / e for d in range(1, 61)); return x, x * 59 / 54
xt, xtc = x2c(O, n); _, x1c = x2c(O1, n1); _, x2cc = x2c(O2, n2)
rows = table_rows(r'^Período\s+X² bruto')
okx = (rows[0][1] == fbr(xt, 2) and rows[0][2] == fbr(xtc, 2) and rows[1][2] == fbr(x1c, 2) and rows[2][2] == fbr(x2cc, 2)
       and rows[0][3] == fbr(chi2.sf(xtc, 59), 3) and rows[1][3] == fbr(chi2.sf(x1c, 59), 3))
chk('4.2: X² bruto/corrigido e p (total, era 1, era 2)', okx, f'{xt:.2f} {xtc:.2f} {x1c:.2f} {x2cc:.2f}')
for lab, cnt, pat in [('total', O, r'Mais sorteadas \(total\)'), ('total', O, r'Menos sorteadas \(total\)'),
                      ('era 2', O2, r'Mais sorteadas \(era 2\)'), ('era 2', O2, r'Menos sorteadas \(era 2\)')]:
    s_ = para(find(pat)); pares = [(int(a), int(b)) for a, b in re.findall(r'(\d\d) \((\d+)\)', s_)]
    mais = pat.startswith('Mais'); lim = pares[-1][1]; lst = dict(pares)
    ok = all(cnt[d] == v for d, v in pares) and len(pares) == 10
    ok &= all(d in lst for d in range(1, 61) if (cnt[d] > lim if mais else cnt[d] < lim))
    chk(f'4.1 ranking {lab} ({"mais" if mais else "menos"})', ok, s_[:60])

# ------------------------------------------------------------------ 4. atrasos, intervalos, ciclos
P = {d: [g['c'] for g in G if d in g['set']] for d in range(1, 61)}
rows = table_rows(r'^Dez  Últ10')
erros = []
for r in rows:
    d = int(r[0]); p = P[d]
    win = [sum(1 for c in p if c > n - N) for N in (10, 25, 50, 100, 300)]
    gaps = [(p[i + 1] - p[i] - 1, p[i], p[i + 1]) for i in range(len(p) - 1)]
    mx = max(gaps)  # maior atraso interno; empate -> o mais recente
    mxv = mx[0]; onde = [gg for gg in gaps if gg[0] == mxv]
    exp_onde = {f'C{a}->C{b}' for _, a, b in onde}
    ok = ([int(x) for x in r[1:6]] == win and int(r[6]) == n - p[-1] and int(r[7]) == mxv and r[8] in exp_onde
          and r[9] == f'C{p[-1]}' and r[10] == fbr((p[-1] - p[0]) / (len(p) - 1), 2))
    if not ok: erros.append((d, r, win, n - p[-1], mxv, exp_onde))
    if p[0] - 1 > mxv or n - p[-1] > mxv: erros.append((d, 'atraso inicial/atual maior que o interno'))
chk('Tabela B: janelas, atraso atual, atraso máximo (e onde), última saída, intervalo médio', len(rows) == 60 and not erros, f'{erros[:3]}')
ng = sum(len(P[d]) - 1 for d in P); mg = sum(P[d][-1] - P[d][0] for d in P) / ng
chk('Intervalos observados e média', TL[find(r'^Intervalos observados')].startswith(f'Intervalos observados: {fbr(ng,0)}; média {fbr(mg,3)}'), f'{ng} {mg:.3f}')
gmax = max(P[d][i + 1] - P[d][i] for d in P for i in range(len(P[d]) - 1))
chk('Maior intervalo da história', f'Maior intervalo da história: {gmax} (atraso de {gmax-1} concursos)' in TL[find(r'^Maior intervalo')], str(gmax))
s51 = para(find(r'^5\.1 ') + 2)
pares = [(int(a), int(b)) for a, b in re.findall(r'(\d\d) \((\d+)\)', s51)]
atual = {d: n - P[d][-1] for d in P}
lim = pares[-1][1]
chk('5.1 maiores atrasos atuais', all(atual[d] == v for d, v in pares) and len(pares) == 15
    and all(d in dict(pares) for d in P if atual[d] > lim), str(pares[:4]))
s52 = para(find(r'^5\.2 ') + 2)
it52 = re.findall(r'(\d\d): (\d+) \(C(\d+)->C(\d+)\)', s52)
ok = all(int(b) == int(cb) - int(ca) - 1 and int(ca) in P[int(a)] and int(cb) in P[int(a)]
         and P[int(a)].index(int(cb)) == P[int(a)].index(int(ca)) + 1 for a, b, ca, cb in it52)
allmax = sorted(((max(P[d][i + 1] - P[d][i] - 1 for i in range(len(P[d]) - 1)), d) for d in P), reverse=True)
chk('5.2 maiores atrasos da história (top 10)', ok and len(it52) == 10 and [int(a) for a, *_ in it52][:3] == [d for _, d in allmax[:3]]
    and int(it52[-1][1]) >= allmax[10][0], str(it52[:2]))
# ciclos
ciclos = []; ini = 1; vistos = set()
for g in G:
    vistos |= g['set']
    if len(vistos) == 60:
        ciclos.append((ini, g['c'], g['c'] - ini + 1)); ini = g['c'] + 1; vistos = set()
abertos = set().union(*[g['set'] for g in G if g['c'] >= ini]) if ini <= n else set()
falt = sorted(set(range(1, 61)) - abertos)
L = [c[2] for c in ciclos]
l53 = TL[find(r'Ciclos completos:')]
chk('5.3 ciclos completos (n, média, mediana, mín, máx)', f'Ciclos completos: {len(L)}; média {fbr(statistics.mean(L),2)}' in l53
    and f'mediana {fbr(statistics.median(L),0)}' in l53 and f'mínimo {min(L)}; máximo {max(L)}' in l53, f'{len(L)} {statistics.mean(L):.2f} {statistics.median(L)} {min(L)} {max(L)}')
su = para(find(r'Últimos ciclos:'))
exp = '; '.join(f'C{a}-C{b} ({k})' for a, b, k in ciclos[-8:])
chk('5.3 últimos 8 ciclos', exp in su, exp[:60])
ia = find(r'CICLO ABERTO')
chk('5.3 ciclo aberto (início, duração, faltantes)', f'começou no C{ini}, {n-ini+1} concursos até o C{n}; faltam {len(falt)} dezenas' in TL[ia]
    and TL[ia + 1].strip() == ' '.join(f'{d:02d}' for d in falt), f'C{ini} {falt}')
# ciclo teórico (cadeia de Markov exata)
dist = {0: 1.0}; cdf = []; mean = 0.0
for t in range(1, 400):
    nd = {}
    for k, pk in dist.items():
        if k == 60: continue
        for j in range(0, 7):
            pj = comb(60 - k, j) * comb(k, 6 - j) / NALL
            if pj: nd[k + j] = nd.get(k + j, 0) + pk * pj
    dist = nd; cdf.append(dist.get(60, 0)); dist[60] = 0; dist = {k: v for k, v in dist.items() if v > 0}
    if t > 1: cdf[-1] += cdf[-2]
mean = sum(1 - c for c in cdf) + 1  # E[T] = soma_{t>=0} P(T>t)
med = next(t + 1 for t, c in enumerate(cdf) if c >= 0.5)
l36 = TL[find(r'Duração média teórica')]
chk('3.6 ciclo teórico: média e mediana', f'Duração média teórica: {fbr(mean,2)} concursos; mediana {med}' in l36, f'{mean:.2f} {med}')
s36 = para(find(r'P\(ciclo <= k\)'))
ok = all(fbr(cdf[int(k) - 1] * 100, 1) == v for k, v in re.findall(r'k=(\d+): ([\d,]+)%', s36))
chk('3.6 P(ciclo <= k)', ok, s36[:50])

# ------------------------------------------------------------------ 5. constantes exatas
hyp = [comb(6, k) * comb(54, 6 - k) / NALL for k in range(7)]
rows = table_rows(r'^Acertos  Probabilidade')
ok = all(r[1] == fbr(hyp[int(r[0])] * 100, 6) + '%' and r[2] == '1 em ' + fbr(1 / hyp[int(r[0])], 1) for r in rows)
chk('3.1 probabilidades de 0 a 6 acertos', ok and len(rows) == 7)
rows = table_rows(r'^Dezenas  Combinações\s+Preço')
ok = True
for r in rows:
    k = int(r[0]); c6 = comb(k, 6)
    p5 = comb(k, 5) * (60 - k) / NALL; p4 = comb(k, 4) * comb(60 - k, 2) / NALL
    ok &= (r[1] == fbr(c6, 0) and r[2] == 'R$ ' + fbr(6 * c6, 2) and r[3] == '1 em ' + fbr(NALL / c6, 0)
           and r[4] == '1 em ' + fbr(1 / p5, 1) and r[5] == '1 em ' + fbr(1 / p4, 1))
chk('3.2 apostas de 6 a 20 dezenas', ok and len(rows) == 15)
l35 = TL[find(r'Dezenas em comum: 0 =')]
chk('3.5 sobreposição entre dois concursos', all(f'{k} = {v}%' in l35 for k, v in
    [(0, fbr(hyp[0]*100, 3)), (1, fbr(hyp[1]*100, 3)), (2, fbr(hyp[2]*100, 3)), (3, fbr(hyp[3]*100, 3))]))

# ------------------------------------------------------------------ 6. pares, trios, sobreposições, repetição
PC = Counter(); TC = Counter()
for g in G:
    for p_ in combinations(g['s'], 2): PC[p_] += 1
    for t_ in combinations(g['s'], 3): TC[t_] += 1
allp = {p_: PC.get(p_, 0) for p_ in combinations(range(1, 61), 2)}
chk('7.1 máximo e mínimo de pares', f'Observado: máximo {max(allp.values())}, mínimo {min(allp.values())}' in TL[find(r'Esperado por par:')])
for pat in (r'15 pares mais frequentes', r'10 pares menos frequentes'):
    s = para(find(pat)); its = re.findall(r'(\d\d)-(\d\d) \((\d+)\)', s)
    ok = all(allp[(int(a), int(b))] == int(c) for a, b, c in its)
    lim = int(its[-1][2]); listed = {(int(a), int(b)) for a, b, _ in its}
    ok &= all(p_ in listed for p_, v in allp.items() if (v > lim if 'mais' in pat else v < lim))
    chk(f'7.1 {pat}', ok, s[:60])
tmax = max(TC.values()); t8 = {t_ for t_, v in TC.items() if v == tmax}
s = para(find(r'Trios com 8 saídas'))
mm_ = re.search(r'Trios com (\d+) saídas \((\d+)\): (.*)$', s)
lst = {tuple(int(x) for x in t_.split('-')) for t_ in re.findall(r'\d\d-\d\d-\d\d', mm_.group(3))} if mm_ else set()
lst = lst if (mm_ and int(mm_.group(1)) == tmax and int(mm_.group(2)) == len(lst)) else set()
chk('7.2 trios com o máximo de saídas', tmax == 8 and lst == t8, f'{len(t8)} trios')
nunca = comb(60, 3) - len(TC)
chk('7.2 trios que nunca saíram', f'Trios que nunca saíram: {fbr(nunca,0)} de 34.220' in TL[find(r'Trios que nunca saíram')], str(nunca))
ov = Counter(); cinco = []
masks = [g['mask'] for g in G]
for i in range(n):
    mi = masks[i]
    for j in range(i + 1, n):
        k = bin(mi & masks[j]).count('1'); ov[k] += 1
        if k == 5: cinco.append((i + 1, j + 1))
rows = table_rows(r'^Em comum  Observado')
chk('7.3 sobreposição entre todos os pares de concursos', all(r[1] == fbr(ov[int(r[0])], 0) for r in rows) and len(rows) == 7, str(dict(ov)))
s = para(find(r'Pares de concursos com 5 dezenas em comum'))
chk('7.3 lista de pares de concursos com 5 em comum', [tuple(map(int, x)) for x in re.findall(r'C(\d+)/C(\d+)', s)] == cinco, f'{len(cinco)} pares')
rows = table_rows(r'^Defasagem  Média de repetidas')
ok = True
for r in rows:
    lag = int(r[0]); cnt = Counter(min(len(G[i]['set'] & G[i - lag]['set']), 4) for i in range(lag, n))
    media = sum(len(G[i]['set'] & G[i - lag]['set']) for i in range(lag, n)) / (n - lag)
    ok &= r[1] == fbr(media, 4) and r[2] == ' '.join(str(cnt[k]) for k in range(5))
chk('7.4 repetição por defasagem (1, 2, 3, 4, 5, 10)', ok and len(rows) == 6)
p2 = 1 - hyp[0] - hyp[1]
def rep2(lag, cond=lambda c: True):
    idx = [i for i in range(lag, n) if cond(G[i]['c'])]
    return sum(1 for i in idx if len(G[i]['set'] & G[i - lag]['set']) >= 2), len(idx) * p2
a1, e1 = rep2(1); a1e1, e1e1 = rep2(1, lambda c: c <= 1139); a1e2, e1e2 = rep2(1, lambda c: c >= 1140)
a2, e2 = rep2(2); a3, e3 = rep2(3)
s74 = para(find(r'Concursos que repetem 2\+ dezenas do imediatamente anterior')) + ' ' + TL[find(r'^   Era 1: \d')] + ' ' + TL[find(r'Defasagem 2: \d')]
ok = (f'{a1} contra {fbr(e1,1)} esperados' in s74 and f'Era 1: {a1e1} vs {fbr(e1e1,1)}' in s74 and f'era 2: {a1e2} vs {fbr(e1e2,1)}' in s74
      and f'Defasagem 2: {a2} vs {fbr(e2,1)}' in s74 and f'defasagem 3: {a3} vs {fbr(e3,1)}' in s74)
chk('7.4 concursos com 2+ repetidas (total, eras, defasagens 2 e 3) e esperados exatos', ok, f'{a1}/{e1:.1f} {a1e1}/{e1e1:.1f} {a1e2}/{e1e2:.1f} {a2} {a3}')
s1 = s0 = t1 = t0 = 0
for i in range(1, n):
    for d in range(1, 61):
        if d in G[i - 1]['set']:
            t1 += 1; s1 += d in G[i]['set']
        else:
            t0 += 1; s0 += d in G[i]['set']
chk('7.4 Markov por dezena', f'= {fbr(s1/t1*100,2)}%; P(sai | não saiu) = {fbr(s0/t0*100,2)}%' in TL[find(r'Markov por dezena')], f'{s1/t1:.4f} {s0/t0:.4f}')

# ------------------------------------------------------------------ 7. distribuições teóricas exatas (Apêndice B) por fórmula
def apB(title):
    i = find('^' + re.escape(title)); out = {}
    j = i + 4
    while j < len(TL) and TL[j].strip():
        a = re.split(r'\s{2,}', TL[j].strip()); out[a[0]] = int(a[1].replace('.', '')); j += 1
    return out
def hyper(K):
    return {str(k): comb(K, k) * comb(60 - K, 6 - k) for k in range(7) if comb(K, k) * comb(60 - K, 6 - k)}
def grupos(G_, tam):
    out = {}
    for r in range(1, 7):
        v = comb(G_, r) * sum((-1) ** i * comb(r, i) * comb(tam * (r - i), 6) for i in range(r + 1))
        if v: out[str(r)] = v
    return out
primos = [p_ for p_ in range(2, 61) if all(p_ % q for q in range(2, int(p_ ** 0.5) + 1))]
fib = {1, 2, 3, 5, 8, 13, 21, 34, 55}
moldura = set(range(1, 11)) | set(range(51, 61)) | {11, 21, 31, 41, 20, 30, 40, 50}
teo = {'B.2 Pares': hyper(30), 'B.3 Baixas (01-30)': hyper(30), 'B.4 Dezenas <= 31': hyper(31), 'B.5 Primos': hyper(len(primos)),
       'B.6 Pares consecutivos': {str(j): comb(5, j) * comb(55, 6 - j) for j in range(6)},
       'B.7 Linhas distintas': grupos(6, 10), 'B.8 Finais distintos': grupos(10, 6), 'B.9 Moldura': hyper(len(moldura)),
       'B.10 Múltiplos de 3': hyper(20), 'B.11 Múltiplos de 5': hyper(12), 'B.12 Fibonacci': hyper(len(fib)),
       'B.13 Amplitude (maior - menor)': {str(a): (60 - a) * comb(a - 1, 4) for a in range(5, 60)}}
for t_, d_ in teo.items():
    chk(f'Apêndice {t_} (fórmula fechada)', apB(t_) == d_ and sum(d_.values()) == NALL)
# soma: programação dinâmica
dp = [[0] * 400 for _ in range(7)]; dp[0][0] = 1
for x in range(1, 61):
    for k in range(6, 0, -1):
        for s_ in range(399, x - 1, -1):
            dp[k][s_] += dp[k - 1][s_ - x]
b1 = apB('B.1 Soma das 6 dezenas')
ok = all(b1[f'{lo}-{lo+4}'] == sum(dp[6][lo:lo + 5]) for lo in range(21, 346, 5))
chk('Apêndice B.1 soma (programação dinâmica)', ok and sum(dp[6]) == NALL)

# ------------------------------------------------------------------ 8. prêmios, arrecadação, payout, Virada
com = [g for g in G if g['w6'] > 0]
mx = max(G, key=lambda g: g['w6'])
l101 = TL[find(r'Concursos com ganhador:')]
chk('10.1 concursos com ganhador, total de ganhadores, máximo', f'Concursos com ganhador: {len(com)} de {fbr(n,0)} ({fbr(len(com)/n*100,2)}%); total de ganhadores: {sum(g["w6"] for g in G)}; máximo num concurso: {mx["w6"]} (C{mx["c"]})' in l101)
cw = Counter(min(g['w6'], 6) for g in G)
chk('10.1 distribuição de ganhadores', ' | '.join(f'{k if k < 6 else "6+"}: {fbr(cw[k],0)}' for k in range(7)) in TL[find(r'Ganhadores por concurso:')])
runs = []; cur = 0; ini = None
for g in G:
    if g['w6'] == 0:
        if cur == 0: ini = g['c']
        cur += 1
    else:
        if cur: runs.append((cur, ini, ini + cur - 1))
        cur = 0
if cur: runs.append((cur, ini, ini + cur - 1))
s = para(find(r'Sequências de acúmulo:'))
chk('10.1 sequências de acúmulo (n, média, maior)', f'Sequências de acúmulo: {len(runs)}; duração média {fbr(sum(r[0] for r in runs)/len(runs),2)} concursos' in s
    and f'Maiores: {max(runs)[0]} (C{max(runs)[1]}-C{max(runs)[2]})' in s, f'{len(runs)} {max(runs)}')
chk('10.1 situação atual do acúmulo', f'Situação atual: {cur} concursos sem ganhador (desde C{ini})' in TL[find(r'Situação atual:')], f'{cur} desde C{ini}')
top = sorted(G, key=lambda g: -g['r6'])[:10]
rows = table_rows(r'^Concurso\s+Data\s+Ganhadores\s+Prêmio por ganhador')
chk('10.2 maiores prêmios individuais', [r for r in rows] == [[f'C{g["c"]}', f'{g["d"]:%d/%m/%Y}', str(g['w6']), 'R$ ' + fbr(g['r6'], 2)] for g in top])
per = [g for g in G if g['c'] >= 1077]
arr = sum(g['arr'] for g in per); pag = sum(g['w6'] * g['r6'] + g['w5'] * g['r5'] + g['w4'] * g['r4'] for g in per)
s = para(find(r'Período com arrecadação')) + ' ' + TL[find(r'Período com arrecadação') + 1]
chk('10.3 arrecadação, prêmios e payout do período', f'Arrecadado: R$ {fbr(arr/1e9,2)} bi' in s and f'R$ {fbr(pag/1e9,2)} bi = {fbr(pag/arr*100,1)}%' in s,
    f'{arr/1e9:.2f} {pag/1e9:.2f} {pag/arr*100:.1f}')
rows = table_rows(r'^Ano\s+Arrecadação\s+Prêmios\s+Payout')
ok = True
for r in rows:
    y = int(r[0]); gs = [g for g in per if g['d'].year == y]
    a_ = sum(g['arr'] for g in gs); p_ = sum(g['w6'] * g['r6'] + g['w5'] * g['r5'] + g['w4'] * g['r4'] for g in gs)
    ok &= r[1] == f'R$ {fbr(a_/1e9,2)} bi' and r[2] == f'R$ {fbr(p_/1e9,2)} bi' and r[3] == fbr(p_ / a_ * 100, 1) + '%'
chk('10.3 payout por ano', ok and len(rows) == 18)
pq = hyp[4]
for a_, b_, lab in [(2850, 2886, 'antes do C2887 (R$ 5,00) -> '), (2887, 3093, 'desde o C2887 (R$ 6,00) -> ')]:
    gs = [g for g in G if a_ <= g['c'] <= b_ and g['arr'] > 0]
    pr = pq / (sum(g['w4'] / g['arr'] for g in gs) / len(gs))
    chk(f'10.4 preço implícito {lab[:14]}', lab + fbr(pr, 2) in para(find(r'Checagem com preço oficial')), f'{pr:.3f}')
rows = table_rows(r'^Concurso\s+Ano\s+Dezenas\s+Ganhadores\s+Esperado')
ok = True; vir = []
for r in rows:
    g = G[int(r[0][1:]) - 1]; vir.append(g['c'])
    ok &= (r[2] == ' '.join(f'{x:02d}' for x in g['s']) and r[3] == str(g['w6']) and r[6] == f'R$ {fbr(g["r6"]/1e6,1)} mi'
           and r[7] == f'R$ {fbr(g["arr"]/1e9,2)} bi')
ok &= all((g['d'].month, g['d'].day) in ((12, 31), (1, 1)) for g in G if g['c'] in vir)
chk('10.6 Mega da Virada (dezenas, ganhadores, prêmio, arrecadação)', ok and len(rows) == 17, str(vir[:3]))
ufs = Counter()
for g in com:
    if not g['cid']: continue
    for part in str(g['cid']).split(';'):
        t_ = part.strip().upper()
        if not t_: continue
        if 'CANAL' in t_ and 'ELETR' in t_: ufs['CANAL ELETRÔNICO'] += 1; continue
        mm = re.search(r'/\s*([A-Z]{2})\s*$', t_)
        ufs[mm.group(1) if mm else t_] += 1
s = para(find(r'^   SP: \d'))
its = re.findall(r'([A-Z][A-Z ÔÉ]*?): (\d+)', s)
chk('10.8 entradas por UF', all(ufs[k.strip()] == int(v) for k, v in its) and len(its) >= 15, str(its[:4]))
ult = G[-1]
chk('Resumo 13: acumulado após o último concurso', f'acumulado R$ {fbr(ult["acum"]/1e6,1)} mi' in para(find(r'^13\. ESTADO APÓS')), fbr(ult['acum'] / 1e6, 1))

# ------------------------------------------------------------------ 9. pré-registro
i0 = find(r'^   PRÉ-REGISTRO MS-PR01'); i1 = find(r'^   SHA-256 das \d+ linhas acima')
bloco = [l[3:] for l in TL[i0:i1]]
nl = int(re.search(r'SHA-256 das (\d+) linhas', TL[i1]).group(1))
h = hashlib.sha256('\n'.join(bloco).encode('utf-8')).hexdigest()
chk('12.4 SHA-256 do pré-registro confere com o bloco publicado', len(bloco) == nl and TL[i1 + 1].strip() == h, h[:16])
top10 = sorted(range(1, 61), key=lambda d: -O2[d])[:10]
chk('12.4 lista P10 = 10 maiores da era 2, sem empate na fronteira', f'Lista fixa P10 (10 maiores P_enc da era 2): {" ".join(f"{d:02d}" for d in sorted(top10))}.' in bloco
    and O2[top10[-1]] > sorted(O2.values(), reverse=True)[10])
mu = sum(Penc[d] for d in top10); s0_ = math.sqrt(6 * (1 / 6) * (5 / 6) * (54 / 59))
pw = lambda N, fr=1.0: norm.cdf((mu - 1) * fr * math.sqrt(N) / s0_ - 1.6449)
txtb = ' '.join(bloco)
chk('12.4 média prevista e poder', f'MS-H01 prevê ~{fbr(mu,3)}' in txtb and f'~{fbr(pw(250)*100,0)}% em N = 250' in txtb
    and f'~{fbr(pw(500)*100,0)}% em N = 500' in txtb and f'~{fbr(pw(1000)*100,0)}% em N = 1.000;' in txtb
    and f'metade: ~{fbr(pw(1000,0.5)*100,0)}% em N = 1.000' in txtb and f'H0 = {fbr(p2*100,2)}%' in txtb, f'mu={mu:.4f}')
chk('12.4 variância 0,7627 por sorteio (hipergeométrica)', fbr(s0_ ** 2, 4) == '0,7627')

# ------------------------------------------------------------------ 10. calendário
dd = Counter((G[i]['d'] - G[i - 1]['d']).days for i in range(1, n))
chk('2.2 intervalos entre sorteios (dias)', ', '.join(f'{k} ({fbr(v,0)})' for k, v in sorted(dd.items())) in para(find(r'Intervalos entre sorteios, em dias')))
py = Counter(g['d'].year for g in G)
chk('2.3 sorteios por ano', ', '.join(f'{k}: {v}' for k, v in sorted(py.items())) in para(find(r'Sorteios por ano:')))


# ------------------------------------------------------------------ 11. checagens extras (esperados e tabelas da seção 6)
l37 = ' '.join(TL[find(r'^3\.7 Pares e trios'):find(r'^3\.7 Pares e trios') + 5])
chk('3.7 esperado por par e por trio', f'n = {fbr(n,0)}: {fbr(n*30/3540,2)}' in l37 and f'n = {fbr(n,0)}: {fbr(n*120/205320,3)}' in l37)
rows = table_rows(r'^Em comum  Observado')
chk('7.3 coluna "Esperado" (exata)', all(r[2] == fbr(comb(n, 2) * hyp[int(r[0])], 1) for r in rows))
rows = table_rows(r'^Defasagem  Média de repetidas')
ok = True
for r in rows:
    lag = int(r[0]); N_ = n - lag
    ok &= r[3] == ' '.join([fbr(N_ * hyp[k], 1) for k in range(4)] + [fbr(N_ * (hyp[4] + hyp[5] + hyp[6]), 1)])
chk('7.4 coluna "Esperado" (exata)', ok)
def corrida_max(c):
    s_ = sorted(c); best = cur = 1
    for a, b in zip(s_, s_[1:]):
        cur = cur + 1 if b == a + 1 else 1; best = max(best, cur)
    return best
def n_max_run_le(Lm):
    # nº de subconjuntos de 6 em 1..60 cujas sequências de consecutivos têm comprimento <= Lm (programação dinâmica)
    f_ = {(0, 0): 1}
    for _ in range(60):
        g_ = {}
        for (k, r), v in f_.items():
            g_[(k, 0)] = g_.get((k, 0), 0) + v
            if k < 6 and r + 1 <= Lm: g_[(k + 1, r + 1)] = g_.get((k + 1, r + 1), 0) + v
        f_ = g_
    return sum(v for (k, r), v in f_.items() if k == 6)
runs_teo = {L_: n_max_run_le(L_) - n_max_run_le(L_ - 1) for L_ in range(1, 7)}
secs = [('6.2 Quantidade de pares', lambda c: sum(1 for x in c if x % 2 == 0), hyper(30)),
        ('6.3 Quantidade de baixas', lambda c: sum(1 for x in c if x <= 30), hyper(30)),
        ('6.4 Quantidade de dezenas <= 31', lambda c: sum(1 for x in c if x <= 31), hyper(31)),
        ('6.5 Quantidade de primos', lambda c: sum(1 for x in c if x in primos), hyper(len(primos))),
        ('6.6a Fibonacci', lambda c: sum(1 for x in c if x in fib), hyper(len(fib))),
        ('6.6b Múltiplos de 3', lambda c: sum(1 for x in c if x % 3 == 0), hyper(20)),
        ('6.6c Múltiplos de 5', lambda c: sum(1 for x in c if x % 5 == 0), hyper(12)),
        ('6.6d Moldura', lambda c: sum(1 for x in c if x in moldura), hyper(len(moldura))),
        ('6.7a Pares de dezenas consecutivas', lambda c: sum(1 for x in c if x + 1 in c), {str(j): comb(5, j) * comb(55, 6 - j) for j in range(6)}),
        ('6.7b Maior sequência', corrida_max, {str(k): v for k, v in runs_teo.items()})]
for tit, fn, teo_ in secs:
    i = find('^' + re.escape(tit)); rows = table_rows(r'^Valor  Sorteios', i)
    cnt = Counter(fn(set(g['raw'])) for g in G)
    ok = len(rows) > 0
    for r in rows:
        k = r[0]; o = cnt.get(int(k), 0); t = teo_.get(k, 0) / NALL
        ok &= r[1] == fbr(o, 0) and r[2] == fbr(o / n * 100, 2) + '%' and r[3] == fbr(t * 100, 3) + '%'
    chk(f'{tit.split(" ")[0]} tabela observado x teórico', ok, str(rows[:2]))


# ------------------------------------------------------------------ 12. conclusões centrais (persistência, backtest, popularidade)
def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r
def spearman(a, b):
    ra, rb = ranks(a), ranks(b); ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return num / math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
def contagem(gs):
    c = Counter(x for g in gs for x in g['raw']); return [c[d] for d in range(1, 61)]
e2 = [g for g in G if g['c'] >= 1140]; e1 = [g for g in G if g['c'] <= 1139]
tam = [len(e2) // 4 + (1 if i < len(e2) % 4 else 0) for i in range(4)]
blocos = []; a_ = 0
for t_ in tam: blocos.append(e2[a_:a_ + t_]); a_ += t_
cb = [contagem(b) for b in blocos]
rho = [[spearman(cb[i], cb[j]) for j in range(4)] for i in range(4)]
media6 = sum(rho[i][j] for i in range(4) for j in range(i + 1, 4)) / 6
rows = table_rows(r'^Sub-bloco\s+S1\s+S2')
ok = all(rows[i][0].endswith(f'C{blocos[i][0]["c"]}-C{blocos[i][-1]["c"]}') and [pbr(x) for x in rows[i][1:]] == [round(rho[i][j], 3) for j in range(4)] for i in range(4))
chk('4.3 matriz de Spearman entre os 4 sub-blocos da era 2', ok, str([round(x, 3) for x in rho[0]]))
rows = table_rows(r'^Comparação\s+ρ\s+p_placebo')
h_ = n // 2; h1 = len(e1) // 2; h2 = len(e2) // 2
esper = {'Todo o histórico: 1ª metade x 2ª metade': spearman(contagem(G[:h_]), contagem(G[h_:])),
         'Era 1 x Era 2': spearman(contagem(e1), contagem(e2)),
         'Era 1: metades': spearman(contagem(e1[:h1]), contagem(e1[h1:])),
         'Era 2: metades': spearman(contagem(e2[:h2]), contagem(e2[h2:])),
         'Era 2: média das 6 correlações entre 4 sub-blocos': media6}
ok = len(rows) == 5 and all(r[1] == fbr(esper[r[0]], 3) for r in rows)
chk('4.3 correlações de persistência (metades, eras, média dos sub-blocos)', ok, str({k[:12]: round(v, 3) for k, v in esper.items()}))
# backtest walk-forward: top-6 da era 2 por frequência acumulada (C1340+); empates: esperança exata do desempate aleatório
hits = []; cnt = Counter()
for g in G:
    if g['c'] >= 1340:
        v = sorted((cnt[d] for d in range(1, 61)), reverse=True); v6 = v[5]
        certos = [d for d in range(1, 61) if cnt[d] > v6]; emp = [d for d in range(1, 61) if cnt[d] == v6]
        hits.append(sum(1 for d in certos if d in g['set']) + (6 - len(certos)) * sum(1 for d in emp if d in g['set']) / len(emp))
    if g['c'] >= 1140:
        for x in g['raw']: cnt[x] += 1
mh = sum(hits) / len(hits); zh = (mh - 0.6) / math.sqrt(6 * 0.1 * 0.9 * 54 / 59 / len(hits))
ter = [len(hits) // 3 + (1 if i < len(hits) % 3 else 0) for i in range(3)]; tm = []; a_ = 0
for t_ in ter: tm.append(sum(hits[a_:a_ + t_]) / t_); a_ += t_
lh = TL[find(r'Top-6 da era \(walk-forward C1340\+\)')]
mt = re.search(r': ([\d,]+) vs 0,600 \(z = \+([\d,]+)\); terços ([\d,]+) / ([\d,]+) / ([\d,]+)', lh)
ok = mt and abs(pbr(mt.group(1)) - mh) < 0.004 and abs(pbr(mt.group(2)) - zh) < 0.15 and all(abs(pbr(mt.group(k + 3)) - tm[k]) < 0.015 for k in range(3))
chk('MS-H02 backtest com desempate fixo (tolerância de desempate)', ok, f'{mh:.4f} z={zh:.2f} terços={[round(x,3) for x in tm]}')
lx = TL[find(r'Sem depender do desempate: [\d,]+ \(z')]
chk('MS-H02 backtest sem depender do desempate (exato)', f'Sem depender do desempate: {fbr(mh,3)} (z = +{fbr(zh,2)}); terços {" / ".join(fbr(x,3) for x in tm)}.' in lx, lx.strip()[:70])
# popularidade: pop4 = (w4/arrecadação) / média móvel centrada de 101 concursos; OLS em 60 indicadoras
import numpy as np
Ap = [g for g in G if g['c'] >= 1077 and g['arr'] > 0]
rat = [g['w4'] / g['arr'] for g in Ap]
ref = []
for i in range(len(rat)):
    jan = rat[max(0, i - 50):i + 51]; ref.append(sum(jan) / len(jan))
y = np.log(np.array(rat) / np.array(ref))
Xd = np.zeros((len(Ap), 60))
for i, g in enumerate(Ap):
    for x in g['raw']: Xd[i, x - 1] = 1
b = np.linalg.lstsq(Xd, y, rcond=None)[0]; r2 = 1 - (y - Xd @ b).var() / y.var()
mult = np.exp(b - b.mean())
rows = table_rows(r'^Dez\s+Mult\s+Rank\s+Dez')
tx = {}
for r in rows:
    tx[int(r[0])] = pbr(r[1]); tx[int(r[3])] = pbr(r[4])
dif = max(abs(tx[d] - mult[d - 1]) for d in range(1, 61))
chk('10.5 modelo de popularidade: R² na amostra', f'R² dentro da amostra {fbr(r2,3)}' in TL[find(r'Validação: R² dentro da amostra')], f'{r2:.4f}')
chk('10.5 Tabela C: multiplicador das 60 dezenas', len(tx) == 60 and dif < 0.0015, f'dif. máx {dif:.4f}')

# ------------------------------------------------------------------ relatório
ok = sum(1 for r in RES if r[0]); tot = len(RES)
lines = [f'AUDITORIA INDEPENDENTE — {ok}/{tot} verificações conferem', '']
lines += [('OK    ' if r[0] else 'FALHA ') + r[1] + ('' if r[0] else f'  -> {r[2]}') for r in RES]
open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
