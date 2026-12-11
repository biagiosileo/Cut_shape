"""
Progetto QGIS per la valutazione visiva delle aste sotto i ponti (punto 4: multi-asta 82, 90; punto 5: 98, 107, 108,
109, 111): sfondo Google Satellite (acceso), Google Maps e OpenStreetMap; un segnalibro per ponte.
Uso (PyQGIS): python progetto_aste_ponti.py <cartella con aste_ponti.gpkg>
"""
import os
import sys

from qgis.core import (QgsApplication, QgsBookmark, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,
                       QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol, QgsPalLayerSettings, QgsProject, QgsRasterLayer,
                       QgsRectangle, QgsReferencedRectangle, QgsRendererCategory, QgsTextBufferSettings, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)

app = QgsApplication([], False); app.initQgis()
cart = os.path.abspath(sys.argv[1]); g = os.path.join(cart, 'aste_ponti.gpkg')
prj = QgsProject.instance(); prj.setCrs(QgsCoordinateReferenceSystem('EPSG:32633'))
prj.writeEntryBool('Paths', '/Absolute', False)
root = prj.layerTreeRoot()


def etichette(l, campo, dim=10, colore=None):
    s = QgsPalLayerSettings(); s.fieldName = campo
    f = QgsTextFormat(); f.setSize(dim); b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(1); f.setBuffer(b)
    if colore:
        from qgis.PyQt.QtGui import QColor
        f.setColor(QColor(colore))
    s.setFormat(f); l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)


def layer(t, nome, sym=None):
    l = QgsVectorLayer(f'{g}|layername={t}', nome, 'ogr'); assert l.isValid(), t
    if sym:
        l.renderer().setSymbol(sym)
    prj.addMapLayer(l, False); root.addLayer(l); return l


l = layer('sezioni_codice', 'Sezione del codice (punto usato per il calcolo)',
          QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '0,166,90', 'size': '4', 'outline_color': 'black'}))
etichette(l, 'Etichetta', 10)
l = layer('aste_sotto_il_ponte', 'Aste sotto il ponte: incrocio con il reticolo e area calcolata dal codice',
          QgsMarkerSymbol.createSimple({'name': 'diamond', 'color': '255,212,0', 'size': '4', 'outline_color': 'black'}))
etichette(l, 'Etichetta', 10, '#003c8f')
layer('tracciato_ponte', 'Ponte (tracciato KML)', QgsLineSymbol.createSimple({'line_color': '227,26,28', 'line_width': '1.6'}))
if QgsVectorLayer(f'{g}|layername=ponte_database', 'x', 'ogr').isValid():
    layer('ponte_database', 'Ponte nel database (coordinata iniziale - finale)',
          QgsLineSymbol.createSimple({'line_color': '255,0,255', 'line_width': '1.0', 'line_style': 'dash'}))
layer('reticolo', 'Reticolo del codice (aste oltre 0.1 km2)',
      QgsLineSymbol.createSimple({'line_color': '31,95,191', 'line_width': '0.5'}))
l = layer('bacini_aste', 'Bacini delle aste (uno per asta)')
cats = []
for k, (v, c) in enumerate([('sezione del codice', '230,85,13'), ('fosso sul tracciato KML (verifica)', '231,41,138')]):
    cats.append(QgsRendererCategory(v, QgsFillSymbol.createSimple({'color': c + ',35', 'outline_color': c,
                                                                   'outline_width': '0.8'}), v))
cats.append(QgsRendererCategory(None, QgsFillSymbol.createSimple({'color': '142,68,173,35', 'outline_color': '142,68,173',
                                                                  'outline_width': '0.8'}), 'bacino di un incrocio'))
l.setRenderer(QgsCategorizedSymbolRenderer('Asta', cats)); etichette(l, 'Etichetta', 9)
for nome, url in (('Google Satellite', 'https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}'),
                  ('Google Maps', 'https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}'),
                  ('OpenStreetMap', 'https://tile.openstreetmap.org/{z}/{x}/{y}.png')):
    r = QgsRasterLayer(f'type=xyz&url={url}&zmax=20&zmin=0', nome, 'wms'); prj.addMapLayer(r, False)
    root.addLayer(r).setItemVisibilityChecked(nome == 'Google Satellite')
bm = prj.bookmarkManager()
tr = QgsVectorLayer(f'{g}|layername=tracciato_ponte', 't', 'ogr')
for f in QgsVectorLayer(f'{g}|layername=sezioni_codice', 's', 'ogr').getFeatures():
    p = f.geometry().asPoint(); e = QgsRectangle(p.x() - 250, p.y() - 250, p.x() + 250, p.y() + 250)
    for t in tr.getFeatures(f'"ID" = {int(f["ID"])}'):
        b = t.geometry().boundingBox(); b.grow(150); e.combineExtentWith(b)
    k = QgsBookmark(); k.setName(f"{int(f['ID'])} - {f['Gruppo']}"); k.setGroup(f['Gruppo'].split(' - ')[0])
    k.setExtent(QgsReferencedRectangle(e, prj.crs())); bm.addBookmark(k)
print(prj.write(os.path.join(cart, 'aste_ponti.qgs')), len(bm.bookmarks()))
