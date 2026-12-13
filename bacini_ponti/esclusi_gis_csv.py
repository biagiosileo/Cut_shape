"""
GIS dei ponti esclusi dal livello 2 e CSV con le coordinate definitive per rilanciare pysheds_bridges_5m.py.

Uso: python esclusi_gis_csv.py <cartella PONTI> <cartella prova rilancio 109/196> <uscita GIS> <uscita CSV>
  <cartella PONTI>/ricalcolo_212          ponti.csv, bacini_afferenti.geojson, reticolo_idrografico.geojson, DEM
  <cartella PONTI>/ricalcolo/input/Database.xlsx
  <cartella PONTI>/revisione_livello2_punto5/Ponti_esclusi.xlsx
  <prova>/porzioni/porzione_57_*, porzione_19_*   rilancio del codice con i punti corretti di 109 e 196

Uscita GIS: esclusi.gpkg (ponte_database, punto_codice, punto_corretto, bacini, reticolo) e ponte_NNN.png
Uscita CSV: ponti_definitivi_212.csv, ponti_livello2_202.csv (formato di ponti.csv), modifiche_coordinate.csv
Gli ID sono quelli originali del database (1-212).
"""
import os
import sys
import textwrap

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from shapely.geometry import LineString, Point, box

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

P, PROVA, OG, OC = sys.argv[1:5]
for d in (OG, OC):
    os.makedirs(d, exist_ok=True)
R = os.path.join(P, 'ricalcolo_212')
CRS = 'EPSG:32633'
a_utm = Transformer.from_crs(4326, 32633, always_xy=True)

# ------------------------------------------------------------------ elenco degli esclusi e punti corretti
E = pd.read_excel(os.path.join(P, 'revisione_livello2_punto5', 'Ponti_esclusi.xlsx')).set_index('ID')
ESC = list(E.index)
assert len(ESC) == 10, ESC
CORR = {}  # ID -> (x, y, A) dal rilancio del codice con il punto sull'asta corretta
for porz in ('porzione_57', 'porzione_19'):
    t = pd.read_csv(os.path.join(PROVA, 'porzioni', f'{porz}_parametri.csv'))
    for _, r in t.iterrows():
        CORR[int(r.ID)] = (r.X_UTM33N, r.Y_UTM33N, r.A_km2, r.Longitude, r.Latitude)
assert set(CORR) == {109, 196}, CORR
ATTESA = {109: 6.636, 196: 87.0}
for i, a in ATTESA.items():
    assert abs(CORR[i][2] - a) < 0.01, (i, CORR[i][2])

# ------------------------------------------------------------------ CSV per il rilancio
righe = open(os.path.join(R, 'ponti.csv')).read().splitlines()
tutte, liv2, mod = [righe[0]], [righe[0]], []
for l in righe[1:]:
    f = l.split(',')
    i = int(f[0])
    if i in CORR:
        mod.append({'ID': i, 'X_vecchia': f[1], 'Y_vecchia': f[2], 'X_nuova': f'{CORR[i][3]:.9f}',
                    'Y_nuova': f'{CORR[i][4]:.9f}', 'porzione': f[3], 'A_vecchia_km2': None, 'A_nuova_km2': CORR[i][2],
                    'Motivo': E.loc[i, 'Motivazione'][:160]})
        f[1], f[2] = mod[-1]['X_nuova'], mod[-1]['Y_nuova']
        l = ','.join(f)
    tutte.append(l)
    if i not in ESC:
        liv2.append(l)
assert len(tutte) == 213 and len(liv2) == 203, (len(tutte), len(liv2))
open(os.path.join(OC, 'ponti_definitivi_212.csv'), 'w').write('\n'.join(tutte) + '\n')
open(os.path.join(OC, 'ponti_livello2_202.csv'), 'w').write('\n'.join(liv2) + '\n')
BAC = gpd.read_file(os.path.join(R, 'bacini_afferenti.geojson'))
BAC['ID'] = BAC.ID.astype(int)
for m in mod:
    m['A_vecchia_km2'] = round(float(BAC.loc[BAC.ID == m['ID'], 'A_km2'].iloc[0]), 3)
pd.DataFrame(mod).to_csv(os.path.join(OC, 'modifiche_coordinate.csv'), index=False)

# ------------------------------------------------------------------ layer GIS
D = pd.read_excel(os.path.join(P, 'ricalcolo', 'input', 'Database.xlsx')).set_index('Unnamed: 0')


def latlon(s):
    la, lo = [float(v.replace('°', '').strip()) for v in str(s).split(',')[:2]]
    return a_utm.transform(lo, la)


att = []
for i in ESC:
    e = E.loc[i]
    att.append({'ID': i, 'SP': e['SP'], 'km': e['km'], 'Punto': int(e['Punto della revisione']), 'Categoria': e['Categoria'],
                'Motivazione': e['Motivazione'], 'A_relazione': str(e['A relazione (km2)']),
                'A_codice': float(e['A codice (km2)']), 'CdA_database': e['CdA idraulica nel database'],
                'CdA_rivalutata': e['CdA idraulica rivalutata'], 'Azione': e['Azione richiesta'], 'Stato': e['Stato']})
A = pd.DataFrame(att).set_index('ID')

lin = []
for i in ESC:
    try:
        lin.append({'ID': i, 'geometry': LineString([latlon(D.loc[i, 'Coordinate iniziali [Lat., Long.]']),
                                                     latlon(D.loc[i, 'Coordinate finali [Lat., Long.]'])])})
    except (ValueError, IndexError):
        print('coordinate del database non leggibili per', i)
g_lin = gpd.GeoDataFrame(lin, crs=CRS)

pc = pd.read_csv(os.path.join(R, 'ponti.csv')).set_index('id')
pts = []
for i in ESC:
    x, y = a_utm.transform(pc.loc[i, 'X'], pc.loc[i, 'Y'])
    a = float(BAC.loc[BAC.ID == i, 'A_km2'].iloc[0])
    d = A.loc[i].to_dict(); d.update(ID=i, A_codice=round(a, 3), Etichetta=f'{i} - {A.loc[i, "Categoria"]} ({a:.3f} km2)',
                                     geometry=Point(x, y))
    pts.append(d)
g_pc = gpd.GeoDataFrame(pts, crs=CRS)
g_cor = gpd.GeoDataFrame([{'ID': i, 'A_km2': CORR[i][2], 'Etichetta': f'{i}: asta corretta {CORR[i][2]:.3f} km2',
                           'geometry': Point(CORR[i][0], CORR[i][1])} for i in CORR], crs=CRS)
bc = BAC[BAC.ID.isin(ESC)].copy()
bc['Tipo'] = 'bacino del codice (database)'
nuovi = []
for porz in ('porzione_57', 'porzione_19'):
    b = gpd.read_file(os.path.join(PROVA, 'porzioni', f'{porz}_bacini_afferenti.geojson'))
    b['ID'] = b.ID.astype(int); b['Tipo'] = 'bacino dell\'asta corretta (rilancio)'; nuovi.append(b)
g_bac = gpd.GeoDataFrame(pd.concat([bc] + nuovi, ignore_index=True), crs=CRS)[['ID', 'A_km2', 'Tipo', 'geometry']]
g_bac['A_km2'] = g_bac.A_km2.astype(float).round(3)
g_bac['Etichetta'] = g_bac.apply(lambda r: f'{r.ID}: {r.A_km2:.3f} km2', axis=1)

# reticolo del codice nei riquadri dei bacini (+500 m)
riq = {}
for i in ESC:
    gg = pd.concat([g_bac[g_bac.ID == i].geometry, g_pc[g_pc.ID == i].geometry])
    riq[i] = box(*gg.total_bounds).buffer(500, join_style=2)
ret = []
for i, q in riq.items():
    t = gpd.read_file(os.path.join(R, 'reticolo_idrografico.geojson'), bbox=tuple(q.bounds))
    ret.append(t.clip(q))
g_ret = gpd.GeoDataFrame(pd.concat(ret, ignore_index=True), crs=CRS).drop_duplicates(subset=['id_ramo'])

gp = os.path.join(OG, 'esclusi.gpkg')
if os.path.exists(gp):
    os.remove(gp)
for nome, g in (('punto_codice', g_pc), ('punto_corretto', g_cor), ('ponte_database', g_lin), ('bacini', g_bac),
                ('reticolo', g_ret)):
    g.to_file(gp, layer=nome, driver='GPKG')

# ------------------------------------------------------------------ immagini
DEM = os.path.join(R, 'dem5m_unico.tif')
COL = {'bacino del codice (database)': 'tab:orange', 'bacino dell\'asta corretta (rilancio)': 'tab:purple'}


def mappa(ax, b, titolo, zoom):
    with rasterio.open(DEM) as r:
        w = from_bounds(*b, r.transform)
        nx = int(min(1600, w.width)); ny = int(round(nx * w.height / w.width))
        z = r.read(1, window=w, out_shape=(ny, nx), resampling=Resampling.bilinear).astype(float) * 0.01
    z[z < -100] = np.nan
    px = (b[2] - b[0]) / nx
    gy, gx = np.gradient(z, px)
    hs = np.cos(np.arctan(np.hypot(gx, gy))) * 0.7 + 0.3 * (-gx / np.hypot(1, np.hypot(gx, gy)))
    ext = [b[0], b[2], b[1], b[3]]
    ax.imshow(hs, cmap='gray', extent=ext)
    ax.imshow(z, cmap='terrain', alpha=0.4, extent=ext)
    q = box(*b)
    g_ret[g_ret.intersects(q)].plot(ax=ax, color='#1f5fbf', lw=0.6 if not zoom else 1.4)
    for _, r in g_bac[(g_bac.ID == i)].iterrows():
        gpd.GeoSeries([r.geometry.boundary]).plot(ax=ax, color=COL[r.Tipo], lw=1.8, label=f'{r.Tipo}: {r.A_km2:.3f} km2')
    g_lin[g_lin.ID == i].plot(ax=ax, color='magenta', lw=3, linestyle='--', label='ponte nel database')
    p = g_pc[g_pc.ID == i].geometry.iloc[0]
    ax.plot(p.x, p.y, 'o', color='#00a65a', mec='k', ms=8, label='punto del codice')
    if i in CORR:
        ax.plot(CORR[i][0], CORR[i][1], 'D', color='gold', mec='k', ms=8, label='punto corretto')
    ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3]); ax.set_title(titolo, fontsize=10)
    ax.ticklabel_format(useOffset=False, style='plain'); ax.tick_params(labelsize=7)


for i in ESC:
    gb = g_bac[g_bac.ID == i].total_bounds
    zz = [g_pc[g_pc.ID == i].total_bounds, g_lin[g_lin.ID == i].total_bounds] + \
        ([np.array([CORR[i][0], CORR[i][1]] * 2)] if i in CORR else [])
    zz = np.array([z for z in zz if np.all(np.isfinite(z))])
    cx, cy = (zz[:, 0].min() + zz[:, 2].max()) / 2, (zz[:, 1].min() + zz[:, 3].max()) / 2
    hz = max(200, (zz[:, 2].max() - zz[:, 0].min()) / 2 + 150, (zz[:, 3].max() - zz[:, 1].min()) / 2 + 150)
    d = max(gb[2] - gb[0], gb[3] - gb[1]) * 0.55 + 200
    mx, my = (gb[0] + gb[2]) / 2, (gb[1] + gb[3]) / 2
    f, ax = plt.subplots(1, 2, figsize=(16, 8.2))
    mappa(ax[0], (mx - d, my - d, mx + d, my + d), f'ID {i}: bacini', False)
    mappa(ax[1], (cx - hz, cy - hz, cx + hz, cy + hz), f'ID {i}: zona del ponte ({2 * hz:.0f} m)', True)
    ax[1].legend(loc='lower left', fontsize=7, framealpha=0.85)
    mot = A.loc[i, 'Motivazione']
    f.suptitle(f'ID {i} - {A.loc[i, "SP"]} km {A.loc[i, "km"]} - punto {A.loc[i, "Punto"]}: {A.loc[i, "Categoria"]} '
               f'({A.loc[i, "Stato"]})\n' + '\n'.join(textwrap.wrap(mot, 190)), fontsize=9)
    f.tight_layout(); f.savefig(os.path.join(OG, f'ponte_{i:03d}.png'), dpi=110); plt.close(f)
print(gp, len(g_pc), 'ponti;', len(g_bac), 'bacini;', len(g_ret), 'tratti di reticolo')
print(os.path.join(OC, 'ponti_definitivi_212.csv'), len(tutte) - 1, '|', os.path.join(OC, 'ponti_livello2_202.csv'),
      len(liv2) - 1, '| modifiche:', [m['ID'] for m in mod])
