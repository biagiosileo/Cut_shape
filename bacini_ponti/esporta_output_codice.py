"""
Raccoglie gli output di pysheds_bridges_5m.py (lancio sui ponti del livello 2) in formato GIS e tabellare.
  output_codice_livello2.gpkg   layer: punti_intersezione (punti del CSV usati dal codice = intersezione
                                attraversamento-asta, con area e distanza di aggancio), bacini, reticolo
  shapefile/                    gli stessi tre layer in shapefile (nomi dei campi abbreviati a 10 caratteri)
  parametri_morfologici.csv/.xlsx   parametri morfologici del codice, un ponte per riga (ID originali)
  confronto_con_ricalcolo_212.csv   differenze rispetto al calcolo precedente sugli stessi ponti
Uso: python esporta_output_codice.py <cartella del lancio> <cartella ricalcolo_212> <cartella uscita>
"""
import os
import sys

import geopandas as gpd
import pandas as pd
from pyproj import Transformer

run, ref, out = sys.argv[1:4]
os.makedirs(os.path.join(out, 'shapefile'), exist_ok=True)
CRS = 'EPSG:32633'
P = pd.read_csv(os.path.join(run, 'parametri morfologici.csv'))
P['ID'] = P.ID.astype(int)
inp = pd.read_csv(os.path.join(run, 'ponti.csv'))
assert sorted(P.ID) == sorted(inp.id), set(P.ID) ^ set(inp.id)
B = gpd.read_file(os.path.join(run, 'bacini_afferenti.geojson')).to_crs(CRS)
B['ID'] = B.ID.astype(int)
R = gpd.read_file(os.path.join(run, 'reticolo_idrografico.geojson')).to_crs(CRS)

# punti usati dal codice: coordinate del CSV (WGS84) riportate in UTM 33N
t = Transformer.from_crs(4326, 32633, always_xy=True)
xy = [t.transform(a, b) for a, b in zip(inp.X, inp.Y)]
pt = gpd.GeoDataFrame({'ID': inp.id.astype(int), 'Lon': inp.X, 'Lat': inp.Y, 'X_UTM33N': [round(a, 2) for a, _ in xy],
                       'Y_UTM33N': [round(b, 2) for _, b in xy], 'Porzione': inp.porzione,
                       'Soglia_celle': inp.soglia},
                      geometry=gpd.points_from_xy([a for a, _ in xy], [b for _, b in xy]), crs=CRS)
pt = pt.merge(P[['ID', 'A_km2', 'Snap_Distance_m']], on='ID').sort_values('ID').reset_index(drop=True)
pt['Etichetta'] = pt.apply(lambda r: f'{r.ID}: {r.A_km2:g} km2', axis=1)
B = B.merge(P[['ID']], on='ID').sort_values('ID').reset_index(drop=True)
assert len(B) == len(P) == len(pt), (len(B), len(P), len(pt))

g = os.path.join(out, 'output_codice_livello2.gpkg')
if os.path.exists(g):
    os.remove(g)
pt.to_file(g, layer='punti_intersezione', driver='GPKG')
B.to_file(g, layer='bacini', driver='GPKG')
R.to_file(g, layer='reticolo', driver='GPKG')
sh = os.path.join(out, 'shapefile')
pt.rename(columns={'Soglia_celle': 'Soglia', 'Snap_Distance_m': 'Snap_m', 'Etichetta': 'Etich'}).to_file(
    os.path.join(sh, 'punti_intersezione.shp'))
B.to_file(os.path.join(sh, 'bacini.shp'))
R.to_file(os.path.join(sh, 'reticolo.shp'))
P.sort_values('ID').to_csv(os.path.join(out, 'parametri_morfologici.csv'), index=False)
P.sort_values('ID').to_excel(os.path.join(out, 'parametri_morfologici.xlsx'), index=False)

# confronto con il calcolo precedente sugli stessi ponti
Q = pd.read_csv(os.path.join(ref, 'parametri morfologici.csv'))
Q['ID'] = Q.ID.astype(int)
Q = Q.set_index('ID').loc[P.ID]
num = [c for c in P.columns if c != 'ID' and pd.api.types.is_numeric_dtype(P[c]) and not pd.api.types.is_bool_dtype(P[c])]
boo = [c for c in P.columns if pd.api.types.is_bool_dtype(P[c])]
D = (P.set_index('ID')[num].astype(float) - Q[num].astype(float)).abs()
for c in boo:
    D[c] = (P.set_index('ID')[c] != Q[c]).astype(float)
num = num + boo
conf = pd.DataFrame({'ID': D.index, 'Diff_max_assoluta': D.max(axis=1).values,
                     'Colonne_diverse': [', '.join(c for c in num if D.loc[i, c] > 1e-9) for i in D.index]})
conf.to_csv(os.path.join(out, 'confronto_con_ricalcolo_212.csv'), index=False)
Bq = gpd.read_file(os.path.join(ref, 'bacini_afferenti.geojson'))
Bq['ID'] = Bq.ID.astype(int)
Bq = Bq.set_index('ID').loc[B.ID]
dg = [B.geometry[k].symmetric_difference(Bq.geometry.iloc[k]).area for k in range(len(B))]
print(g, len(pt), 'punti,', len(B), 'bacini,', len(R), 'tratti di reticolo,', f'{R.length.sum() / 1000:.0f} km')
print('ponti con parametri diversi dal ricalcolo_212:', int((conf.Diff_max_assoluta > 1e-9).sum()),
      '| area massima di differenza tra i bacini (m2):', round(max(dg), 3))
