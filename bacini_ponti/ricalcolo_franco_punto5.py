"""
Punto 5: ricalcolo del franco per 107, 108, 109 con l'area del canale sotto il ponte, usando i dati del foglio di
lavoro idraulico (sezione dal DTM, pendenza, quote, tirante h0 e portata di Forti calcolati dagli ispettori sull'area
del ramo piccolo). Ks e' tarato perche' la sezione restituisca h0 con la portata del foglio; poi si ricalcola il
tirante con la portata di Forti (a = 2.25, b = 0.5) sull'area del canale. Due varianti: sezione DTM intera e sezione
limitata alla luce del ponte (pareti verticali alle spalle).
Uso: python3 ricalcolo_franco_punto5.py <punto5_idr.json estratto dal foglio di lavoro>
"""
import json
import math
import sys

D = json.load(open(sys.argv[1]))
forti = lambda A: (2.25 * 500 / (A + 125) + 0.5) * A
LUCE = {'107': 12.5, '108': 18.9, '109': 12.85}
ALT = {'107': [7.160, 7.906], '108': [9.178, 9.457], '109': [6.636]}


def geom(pts, h, lim=None):
    xs = [p[0] for p in pts]; z = [p[1] for p in pts]; zmin = min(z); d = [v - zmin for v in z]
    xc = xs[d.index(0.0)]
    X, Y = [], []
    for (x0, d0), (x1, d1) in zip(zip(xs, d), zip(xs[1:], d[1:])):
        for j in range(200):
            t = j / 200; X.append(x0 + t * (x1 - x0)); Y.append(d0 + t * (d1 - d0))
    X.append(xs[-1]); Y.append(d[-1])
    A = P = 0.0
    for j in range(len(X) - 1):
        xa, xb, ya, yb = X[j], X[j + 1], Y[j], Y[j + 1]
        if lim and (min(xa, xb) < xc - lim / 2 or max(xa, xb) > xc + lim / 2):
            continue
        wa, wb = max(h - ya, 0), max(h - yb, 0)
        if wa > 0 or wb > 0:
            A += (wa + wb) / 2 * (xb - xa)
            P += math.hypot(xb - xa, yb - ya) * (1 if (wa > 0 and wb > 0) else 0.5)
    if lim:
        for xe in (xc - lim / 2, xc + lim / 2):
            j = min(range(len(X)), key=lambda q: abs(X[q] - xe)); P += max(h - Y[j], 0)
    else:
        P += max(h - Y[0], 0) + max(h - Y[-1], 0)
    return A, P


def Q(pts, h, ks, i, lim=None):
    A, P = geom(pts, h, lim)
    return 0 if A <= 0 else ks * A * (A / P) ** (2 / 3) * math.sqrt(i)


def tirante(pts, q, ks, i, lim=None):
    lo, hi = 0.001, 30
    for _ in range(60):
        m = (lo + hi) / 2; lo, hi = (m, hi) if Q(pts, m, ks, i, lim) < q else (lo, m)
    return m


cls = lambda F: 'Alta' if F < 0.8 else 'Medio-Alta' if F < 1 else 'Media' if F < 1.2 else 'Medio-Bassa' if F < 1.5 else 'Bassa'
for k, v in D.items():
    pts, i, s, Q0 = v['sez'], v['i'], v['sor'], v['Q']
    cl, h0 = s['Quota intradosso '] - s['Quota fondo alveo'], s['ho']
    print(f"== {k}: A {v['A']:.3f} km2, Q {Q0:.2f} m3/s, i {i:.4f}, h0 {h0} m, spazio libero {cl:.2f} m, F {s['F (P2)']:.2f} m")
    for lim, lab in ((None, 'sezione DTM intera'), (LUCE[k], f'sezione limitata alla luce {LUCE[k]} m')):
        ks = Q0 / Q(pts, h0, 1, i, lim)
        for A in ALT[k]:
            q = forti(A); h = tirante(pts, q, ks, i, lim)
            print(f'   {lab:34s} Ks {ks:5.1f} | A {A:.3f} Q {q:5.1f}: h {h:.2f} F {cl - h:5.2f} {cls(cl - h)}')
        for ks2 in (25, 35):
            q = forti(ALT[k][0]); h = tirante(pts, q, ks2, i, lim)
            print(f'      Ks {ks2}: h {h:.2f} F {cl - h:5.2f} {cls(cl - h)}')
