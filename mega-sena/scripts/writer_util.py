import numpy as np, math
def br(x, d=2):
    if x is None or (isinstance(x,float) and (math.isnan(x) or math.isinf(x))): return 'n/d'
    s = f"{x:,.{d}f}"
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')
def bri(x): return br(x, 0)
def pv(p):
    if p is None or (isinstance(p,float) and math.isnan(p)): return 'n/d'
    if p < 0.001: return '<0,001'
    return br(p, 3)
def brl(x): return 'R$ ' + br(x, 2)
def mi(x): return 'R$ ' + br(x/1e6, 1) + ' mi'
def bi(x): return 'R$ ' + br(x/1e9, 2) + ' bi'
def dz(d): return f"{int(d):02d}"
def dzs(lst): return ' '.join(dz(x) for x in lst)
def sgn(x, d=2):
    return ('+' if x>=0 else '') + br(x, d)
def table(headers, rows, aligns=None):
    cols = len(headers)
    rows = [[str(c) for c in r] for r in rows]
    w = [max(len(str(headers[i])), *(len(r[i]) for r in rows)) if rows else len(str(headers[i])) for i in range(cols)]
    aligns = aligns or (['l'] + ['r']*(cols-1))
    def fmt(r):
        return '  '.join((r[i].ljust(w[i]) if aligns[i]=='l' else r[i].rjust(w[i])) for i in range(cols)).rstrip()
    out = [fmt([str(h) for h in headers]), '  '.join('-'*w[i] for i in range(cols))]
    out += [fmt(r) for r in rows]
    return out
def h1(t):
    bar = '='*100
    return ['', bar, t, bar]
def h2(t):
    return ['', t, '-'*min(100, max(len(t), 20))]
