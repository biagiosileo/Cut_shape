"""
Immagine di confronto tra il bacino calcolato dal codice nel punto del ponte e il bacino con l'area della relazione:
quadro d'insieme del bacino del codice e riquadro ingrandito sul ponte, con reticolo del codice, punti di calcolo e
sfondo a ombreggiatura del rilievo (DEM a 5 m).
Uso: python mappa_confronto_bacini.py <ID> <cartella confronto> <bacini_afferenti.geojson> <reticolo.geojson>
        <tracciati.gpkg> <ponti.csv> <A_relazione_km2> <out.png>
"""
import os
import sys

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
from matplotlib.colors import LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from pyproj import Transformer
from shapely.geometry import box

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ID, cart, f_bac, f_ret, f_tr, f_ponti, a_rel, out = sys.argv[1:9]
ID, a_rel = int(ID), float(a_rel)
B = gpd.read_file(f_bac).to_crs(32633)
bc = B[B.ID.astype(float) == ID]
a_cod = bc.area.sum() / 1e6
br = gpd.read_file(os.path.join(cart, 'bacino_relazione_tutti.gpkg')); br = br[br.DN == 1]
sr = pd.read_csv(os.path.join(cart, 'sezione_relazione.csv')).iloc[0]
P = pd.read_csv(f_ponti).set_index('id')
xs, ys = Transformer.from_crs(4326, 32633, always_xy=True).transform(P.X[ID], P.Y[ID])
tr = gpd.read_file(f_tr); tr = tr[tr.ID == ID]


def ombra(f, scala):
    with rasterio.open(f) as s:
        z = s.read(1).astype(float); e = s.bounds; nd = s.nodata
    z[z == nd] = np.nan
    z = z * scala
    z = np.where(np.isnan(z), np.nanmin(z), z)
    return LightSource(315, 45).hillshade(z, vert_exag=2, dx=(e.right - e.left) / z.shape[1],
                                          dy=(e.top - e.bottom) / z.shape[0]), (e.left, e.right, e.bottom, e.top)


x0, y0, x1, y1 = bc.total_bounds
R = gpd.read_file(f_ret, bbox=(x0 - 500, y0 - 500, x1 + 500, y1 + 500)).to_crs(32633)
fig = plt.figure(figsize=(14, 9.5))
ax = fig.add_axes([0.02, 0.06, 0.47, 0.86]); ax2 = fig.add_axes([0.51, 0.06, 0.47, 0.86])
h, ext = ombra(os.path.join(cart, 'dem25.tif'), 0.01)
ax.imshow(h, cmap='gray', extent=ext, alpha=0.55)
R.clip(bc.buffer(300)).plot(ax=ax, color='#3a7bd5', lw=0.35)
bc.boundary.plot(ax=ax, color='#0b3c8c', lw=1.6)
bc.plot(ax=ax, color='#3a7bd5', alpha=0.12)
br.plot(ax=ax, color='#ff7f0e', alpha=0.8)
ax.plot(xs, ys, marker='*', color='red', ms=16, mec='k')
m = 900
ax.set_xlim(x0 - m, x1 + m); ax.set_ylim(y0 - m, y1 + m)
# riquadro: ponte e bacino con l'area della relazione, quadrato con margine
bx0, by0, bx1, by1 = br.total_bounds
zx0, zy0 = min(xs - 600, bx0) - 300, min(ys - 600, by0) - 300
zx1, zy1 = max(xs + 600, bx1) + 300, max(ys + 600, by1) + 300
lato = max(zx1 - zx0, zy1 - zy0); cxz, cyz = (zx0 + zx1) / 2, (zy0 + zy1) / 2
zx0, zx1, zy0, zy1 = cxz - lato / 2, cxz + lato / 2, cyz - lato / 2, cyz + lato / 2
ax.add_patch(Rectangle((zx0, zy0), lato, lato, fill=False, ec='k', lw=1.2, ls='--'))
ax.set_title(f'Ponte {ID}: bacino calcolato dal codice nel punto del ponte = {a_cod:.1f} km2', fontsize=11)
# riquadro ingrandito
h2, ext2 = ombra(os.path.join(cart, 'dem_m.tif'), 1.0)
ax2.imshow(h2, cmap='gray', extent=ext2, alpha=0.6)
zona = box(zx0, zy0, zx1, zy1)
R.clip(zona).plot(ax=ax2, color='#3a7bd5', lw=1.0)
bc.boundary.clip(zona).plot(ax=ax2, color='#0b3c8c', lw=1.6)
br.plot(ax=ax2, color='#ff7f0e', alpha=0.35, ec='#d35400', lw=1.4)
tr.plot(ax=ax2, color='red', lw=4)
ax2.plot(xs, ys, marker='o', color='#00a65a', ms=11, mec='k')
ax2.plot(sr.X, sr.Y, marker='o', color='#ff7f0e', ms=11, mec='k')
ax2.annotate(f'ponte e sezione del codice\n{a_cod:.1f} km2', (xs, ys), xytext=(25, -45), textcoords='offset points',
             fontsize=10, fontweight='bold', arrowprops=dict(arrowstyle='-', color='k'),
             bbox=dict(boxstyle='round', fc='white', alpha=0.85))
ax2.annotate(f'sezione con {sr.A_km2:.2f} km2\n(a {sr.Dist_ponte_m:.0f} m dal ponte)', (sr.X, sr.Y), xytext=(15, 25),
             textcoords='offset points', fontsize=10, fontweight='bold', arrowprops=dict(arrowstyle='-', color='k'),
             bbox=dict(boxstyle='round', fc='white', alpha=0.85))
ax2.plot(xs, ys, marker='*', color='red', ms=16, mec='k', zorder=5)
ax2.set_xlim(zx0, zx1); ax2.set_ylim(zy0, zy1)
ax2.set_title(f'Dettaglio attorno al ponte ({lato / 1000:.1f} x {lato / 1000:.1f} km)', fontsize=11)
for a in (ax, ax2):
    a.set_xticks([]); a.set_yticks([]); a.set_aspect('equal'); a.set_xlabel(''); a.set_ylabel('')
# barre di scala
for a, L, t in ((ax, 5000, '5 km'), (ax2, 500, '500 m')):
    xl, yl = a.get_xlim(), a.get_ylim()
    bx, by = xl[0] + 0.05 * (xl[1] - xl[0]), yl[0] + 0.04 * (yl[1] - yl[0])
    a.plot([bx, bx + L], [by, by], color='k', lw=4); a.text(bx + L / 2, by + 0.015 * (yl[1] - yl[0]), t, ha='center')
    a.text(xl[1] - 0.05 * (xl[1] - xl[0]), yl[1] - 0.08 * (yl[1] - yl[0]), 'N', fontsize=14, fontweight='bold', ha='center')
leg = [Patch(fc='#3a7bd5', alpha=0.3, ec='#0b3c8c', lw=1.6, label=f'bacino del codice nel punto del ponte ({a_cod:.1f} km2)'),
       Patch(fc='#ff7f0e', alpha=0.6, ec='#d35400', label=f'bacino con area pari alla relazione piu\' vicino al ponte ({sr.A_km2:.2f} km2)'),
       Line2D([], [], color='#3a7bd5', lw=1, label='reticolo del codice (aste oltre 0.1 km2)'),
       Line2D([], [], color='red', lw=4, label='ponte (tracciato KML)'),
       Line2D([], [], marker='*', color='red', ls='', ms=14, mec='k', label='posizione del ponte')]
fig.legend(handles=leg, loc='lower center', ncol=3, fontsize=10, frameon=False)
fig.text(0.5, 0.965, f'Ponte {ID}: area della relazione {a_rel:g} km2 contro {a_cod:.1f} km2 del codice', ha='center',
         fontsize=14, fontweight='bold')
fig.text(0.99, 0.005, 'Sfondo: ombreggiatura del rilievo dal DEM a 5 m. UTM 33N (EPSG:32633).', ha='right', fontsize=8,
         color='#555555')
fig.savefig(out, dpi=150)
print(out, a_cod)
