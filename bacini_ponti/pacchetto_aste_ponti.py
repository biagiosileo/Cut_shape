"""
Materiale per valutare visivamente quale asta attraversa i ponti multi-asta e da verificare: per ogni ponte un'immagine
(ombreggiatura del rilievo dal DEM a 5 m, reticolo del codice, tracciato del ponte, incroci con l'area, bacini delle
aste) e un GeoPackage con gli stessi layer per il progetto QGIS con sfondo satellitare.
Uso: python pacchetto_aste_ponti.py <cartella incroci_5m_b> <ricalcolo_212> <cartella verifiche 5 ponti> <out_dir>
        [ID separati da virgola: solo questi ponti]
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
from pyproj import Transformer
from rasterio.windows import from_bounds
from shapely.geometry import Point, box

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

inc, ric, ver, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
GRUPPI = {82: 'punto 4 - multi-asta', 90: 'punto 4 - multi-asta', 98: 'punto 5 - da verificare',
          107: 'punto 5 - da verificare', 108: 'punto 5 - da verificare', 109: 'punto 5 - da verificare',
          111: 'punto 5 - da verificare'}
# controllo su tutto il database: altri ponti sotto cui passa piu' di un corso d'acqua di una certa importanza
for _i in (58, 164, 174, 196):
    GRUPPI[_i] = 'punto 2 - refuso'
for _i in (78, 79, 62, 10, 74, 84, 94, 37, 57, 31, 162, 190, 146):
    GRUPPI[_i] = 'compatibile - piu\' aste sotto il ponte'
IDS = [int(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else list(GRUPPI)
P = pd.read_csv(os.path.join(ric, 'ponti.csv')).set_index('id')
D = pd.read_csv(os.path.join(ric, 'parametri morfologici.csv')); D['ID'] = D.ID.astype(int); D = D.set_index('ID')
tr = Transformer.from_crs(4326, 32633, always_xy=True)
Q = pd.read_csv(os.path.join(inc, 'incroci_punti.csv'))
M = pd.read_csv(os.path.join(inc, 'parametri morfologici.csv')); M['ID'] = M.ID.astype(int)
Q = Q.merge(M[['ID', 'A_km2']].rename(columns={'ID': 'id'}), on='id')
Q = Q[Q.ID_ponte.isin(IDS)]
T = gpd.read_file(os.path.join(inc, 'tracciati.gpkg')); T = T[T.ID.isin(IDS)]
Bi = gpd.read_file(os.path.join(inc, 'bacini_afferenti.geojson')).to_crs(32633); Bi['ID'] = Bi.ID.astype(float).astype(int)
Br = gpd.read_file(os.path.join(ric, 'bacini_afferenti.geojson')).to_crs(32633); Br['ID'] = Br.ID.astype(float).astype(int)

sez, pti, bac = [], [], []
for i in IDS:
    x, y = tr.transform(P.X[i], P.Y[i])
    sez.append({'ID': i, 'Gruppo': GRUPPI[i], 'A_km2': D.A_km2[i], 'Etichetta': f'{i}: sezione del codice {D.A_km2[i]:.3f} km2',
                'geometry': Point(x, y)})
    g = Br[Br.ID == i].geometry.union_all()
    bac.append({'ID_ponte': i, 'Asta': 'sezione del codice', 'A_km2': round(g.area / 1e6, 3), 'geometry': g})
    for _, q in Q[Q.ID_ponte == i].iterrows():
        pti.append({'ID_ponte': i, 'ID_punto': int(q.id), 'A_km2': q.A_km2, 'Dist_sezione_m': q.Dist_punto_ponte_m,
                    'Etichetta': f'{q.A_km2:.3f} km2', 'geometry': Point(q.X_UTM33N, q.Y_UTM33N)})
        if abs(q.A_km2 - D.A_km2[i]) > 0.05 * max(q.A_km2, D.A_km2[i]):
            g = Bi[Bi.ID == int(q.id)].geometry.union_all()
            bac.append({'ID_ponte': i, 'Asta': f'incrocio {int(q.id)}', 'A_km2': round(g.area / 1e6, 3), 'geometry': g})
# 98: fosso sul tracciato KML (sotto 0.1 km2, verifica con la procedura del manuale)
if 98 in IDS:
    g98 = gpd.read_file(os.path.join(ver, 'ID98', 'qgis', 'punto_b', 'p98b_bacino.gpkg')).geometry.union_all()
    bac.append({'ID_ponte': 98, 'Asta': 'fosso sul tracciato KML (verifica)', 'A_km2': round(g98.area / 1e6, 3), 'geometry': g98})
# 164: sezione piu' vicina con l'area della relazione (0.79 km2, a 1.2 km dal ponte), da confronto_164
f164 = os.path.join(os.path.dirname(os.path.abspath(ver)), 'confronto_164', 'bacino_relazione_tutti.gpkg')
if 164 in IDS and os.path.exists(f164):
    g = gpd.read_file(f164); g = g[g.DN == 1].geometry.union_all()
    bac.append({'ID_ponte': 164, 'Asta': 'area pari alla relazione, a 1.2 km dal ponte', 'A_km2': round(g.area / 1e6, 3),
                'geometry': g})
S = gpd.GeoDataFrame(sez, crs=32633); Pt = gpd.GeoDataFrame(pti, crs=32633)
B = gpd.GeoDataFrame(bac, crs=32633).sort_values('A_km2', ascending=False)
B['Etichetta'] = [f'{i}: {a:g} km2' for i, a in zip(B.ID_ponte, B.A_km2)]
zona = S.buffer(1500).union_all()
R = gpd.read_file(os.path.join(ric, 'reticolo_idrografico.geojson'), bbox=tuple(zona.bounds)).to_crs(32633).clip(zona)
f_g = os.path.join(out, 'aste_ponti.gpkg')
if os.path.exists(f_g):
    os.remove(f_g)
S.to_file(f_g, layer='sezioni_codice', driver='GPKG'); Pt.to_file(f_g, layer='aste_sotto_il_ponte', driver='GPKG')
T.to_file(f_g, layer='tracciato_ponte', driver='GPKG'); B.to_file(f_g, layer='bacini_aste', driver='GPKG')
R.to_file(f_g, layer='reticolo', driver='GPKG')
# posizione del ponte nel database: linea tra coordinata iniziale e finale
cc = os.path.join(os.path.dirname(os.path.abspath(ric)), 'ricalcolo', 'coordinate', 'controllo_coordinate.gpkg')
if os.path.exists(cc):
    DSb = gpd.read_file(cc, layer='db_attraversamento_inizio_fine').to_crs(32633)
    DSb = DSb[DSb.ID.isin(IDS)][['ID', 'geometry']].copy()
    DSb['Lungh_m'] = DSb.length.round(1)
    DSb.to_file(f_g, layer='ponte_database', driver='GPKG')

# immagini
dem = os.path.join(ric, 'dem5m_unico.tif')
COL = ['#e6550d', '#8e44ad', '#2ca25f', '#a6761d', '#e7298a']
for i in IDS:
    s = S[S.ID == i].geometry.iloc[0]
    t = T[T.ID == i]
    c = t.geometry.union_all().centroid if len(t) else s
    lato = max(700, (t.length.max() if len(t) else 0) + 500)
    x0, y0, x1, y1 = c.x - lato / 2, c.y - lato / 2, c.x + lato / 2, c.y + lato / 2
    with rasterio.open(dem) as src:
        z = src.read(1, window=from_bounds(x0, y0, x1, y1, src.transform)).astype(float)
        nd, sc = src.nodata, (src.scales[0] if src.scales else 1)
    z = np.where(z == nd, np.nan, z * sc); z = np.where(np.isnan(z), np.nanmin(z), z)
    h = LightSource(315, 45).hillshade(z, vert_exag=3, dx=5, dy=5)
    fig, ax = plt.subplots(figsize=(10, 10.6))
    ax.imshow(h, cmap='gray', extent=(x0, x1, y0, y1), alpha=0.6)
    fr = box(x0, y0, x1, y1)
    bb = B[B.ID_ponte == i].reset_index(drop=True)
    leg = []
    for k, b in bb.iterrows():
        col = COL[k % len(COL)]
        gb = gpd.GeoSeries([b.geometry], crs=32633)
        gb.clip(fr).plot(ax=ax, color=col, alpha=0.12)
        gb.boundary.clip(fr).plot(ax=ax, color=col, lw=2)
        leg.append(Line2D([], [], color=col, lw=3, label=f'bacino {b.Asta}: {b.A_km2:g} km2'))
    R.clip(fr).plot(ax=ax, color='#1f5fbf', lw=1.2)
    t.plot(ax=ax, color='red', lw=5)
    for k, (_, p) in enumerate(Pt[Pt.ID_ponte == i].sort_values('Dist_sezione_m').iterrows()):
        ax.plot(p.geometry.x, p.geometry.y, 'D', color='#ffd400', mec='k', ms=9)
        if p.Dist_sezione_m < 10 and abs(p.A_km2 - D.A_km2[i]) <= 0.05 * D.A_km2[i]:
            continue  # coincide con la sezione del codice (area in legenda)
        off = [(10, 10), (10, -22), (-95, 10), (-95, -22)][k % 4]
        ax.annotate(f'{p.A_km2:.3f} km2', (p.geometry.x, p.geometry.y), xytext=off, textcoords='offset points',
                    fontsize=10, fontweight='bold', bbox=dict(boxstyle='round', fc='white', alpha=0.85))
    ax.plot(s.x, s.y, 'o', color='#00a65a', mec='k', ms=12)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect('equal'); ax.set_xlabel(''); ax.set_ylabel('')
    L = 100 if lato < 1500 else 500
    ax.plot([x0 + 0.05 * lato, x0 + 0.05 * lato + L], [y0 + 0.04 * lato] * 2, color='k', lw=4)
    ax.text(x0 + 0.05 * lato + L / 2, y0 + 0.055 * lato, f'{L} m', ha='center')
    ax.text(x1 - 0.05 * lato, y1 - 0.07 * lato, 'N', fontsize=14, fontweight='bold', ha='center')
    leg += [Line2D([], [], color='red', lw=5, label='ponte (tracciato KML)'),
            Line2D([], [], color='#1f5fbf', lw=1.2, label='reticolo del codice'),
            Line2D([], [], marker='D', color='#ffd400', mec='k', ls='', ms=9, label='incrocio ponte-reticolo, area calcolata'),
            Line2D([], [], marker='o', color='#00a65a', mec='k', ls='', ms=11, label=f'sezione del codice ({D.A_km2[i]:.3f} km2)')]
    ax.legend(handles=leg, loc='upper left', fontsize=9, framealpha=0.9)
    ax.set_title(f'Ponte {i} ({GRUPPI[i]}): aste che passano sotto il ponte', fontsize=13, fontweight='bold')
    fig.text(0.99, 0.01, 'Sfondo: ombreggiatura del rilievo dal DEM a 5 m. UTM 33N.', ha='right', fontsize=8, color='#555555')
    fig.tight_layout(); fig.savefig(os.path.join(out, f'ponte_{i}_aste.png'), dpi=130); plt.close(fig)
print(f_g, len(S), len(Pt), len(B), len(R))
