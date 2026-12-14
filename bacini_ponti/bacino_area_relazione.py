"""
Cerca vicino a un ponte la sezione il cui bacino ha l'area della relazione (r.watershed sul DEM a 5 m, come nel
manuale) e la delinea con r.water.outlet. Scrive il bacino, la sezione e l'ombreggiatura del rilievo.
Uso (Python di QGIS): python bacino_area_relazione.py <X_ponte> <Y_ponte> <A_relazione_km2> <raggio_ricerca_m>
        <buffer_m> <dem> <out_dir>
"""
import os
import sys

sys.path.append('/usr/share/qgis/python/plugins')
import numpy as np
from osgeo import gdal
from qgis.core import QgsApplication

app = QgsApplication([], False); app.initQgis()
from processing.core.Processing import Processing  # noqa: E402
Processing.initialize()
import processing  # noqa: E402

x, y, a_rel, raggio, buf, dem, out = (float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]),
                                      float(sys.argv[5]), sys.argv[6], sys.argv[7])
os.makedirs(out, exist_ok=True)
f = lambda n: os.path.join(out, n)
win = f'{x - buf},{x + buf},{y - buf},{y + buf} [EPSG:32633]'
processing.run('gdal:cliprasterbyextent', {'INPUT': dem, 'PROJWIN': win, 'OUTPUT': f('dem_ritaglio.tif')})
processing.run('gdal:translate', {'INPUT': f('dem_ritaglio.tif'), 'EXTRA': '-unscale -ot Float32', 'OUTPUT': f('dem_m.tif')})
processing.run('grass7:r.watershed', {'elevation': f('dem_m.tif'), 'threshold': 4000, '-s': True, '-a': True,
               'GRASS_REGION_CELLSIZE_PARAMETER': 5, 'accumulation': f('accumulo.tif'), 'drainage': f('direzioni.tif')})
processing.run('gdal:hillshade', {'INPUT': f('dem_m.tif'), 'BAND': 1, 'Z_FACTOR': 2, 'AZIMUTH': 315, 'ALTITUDE': 45,
               'OUTPUT': f('ombreggiatura.tif')})
ds = gdal.Open(f('accumulo.tif')); gt = ds.GetGeoTransform(); A = ds.ReadAsArray() * 25 / 1e6
rr, cc = np.indices(A.shape)
cx, cy = gt[0] + (cc + 0.5) * gt[1], gt[3] + (rr + 0.5) * gt[5]
d = np.hypot(cx - x, cy - y)
ok = (d <= raggio) & (np.abs(A - a_rel) <= 0.05 * a_rel)
k = np.argmin(np.where(ok, d, np.inf))
r0, c0 = np.unravel_index(k, A.shape)
xs, ys = float(cx[r0, c0]), float(cy[r0, c0])
print(f'sezione con area {A[r0, c0]:.3f} km2 a {d[r0, c0]:.0f} m dal ponte: {xs:.2f} {ys:.2f}')
processing.run('grass7:r.water.outlet', {'input': f('direzioni.tif'), 'coordinates': f'{xs},{ys} [EPSG:32633]',
               'GRASS_REGION_CELLSIZE_PARAMETER': 5, 'output': f('bacino_relazione.tif')})
processing.run('gdal:polygonize', {'INPUT': f('bacino_relazione.tif'), 'BAND': 1, 'FIELD': 'DN', 'EIGHT_CONNECTEDNESS': True,
               'OUTPUT': f('bacino_relazione_tutti.gpkg')})
with open(f('sezione_relazione.csv'), 'w') as fp:
    fp.write(f'X,Y,A_km2,Dist_ponte_m\n{xs:.2f},{ys:.2f},{A[r0, c0]:.3f},{d[r0, c0]:.0f}\n')
