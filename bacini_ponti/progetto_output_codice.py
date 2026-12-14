"""
Progetto QGIS degli output del codice sul livello 2 (output_codice_livello2.gpkg di esporta_output_codice.py):
punti di intersezione con l'area, bacini, reticolo; sfondo Google Satellite (acceso), Google Maps e OpenStreetMap.
Uso (PyQGIS): python progetto_output_codice.py <cartella con output_codice_livello2.gpkg>
"""
import os
import sys

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol,
                       QgsPalLayerSettings, QgsProject, QgsRasterLayer, QgsTextBufferSettings, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)

app = QgsApplication([], False); app.initQgis()
cart = os.path.abspath(sys.argv[1]); g = os.path.join(cart, 'output_codice_livello2.gpkg')
prj = QgsProject.instance(); prj.setCrs(QgsCoordinateReferenceSystem('EPSG:32633'))
prj.writeEntryBool('Paths', '/Absolute', False)
root = prj.layerTreeRoot()


def layer(t, nome, sym):
    l = QgsVectorLayer(f'{g}|layername={t}', nome, 'ogr'); assert l.isValid(), t
    l.renderer().setSymbol(sym); prj.addMapLayer(l, False); root.addLayer(l); return l


l = layer('punti_intersezione', 'Punti usati dal codice (intersezione attraversamento-asta)',
          QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '227,26,28', 'size': '3', 'outline_color': 'black'}))
s = QgsPalLayerSettings(); s.fieldName = 'Etichetta'
f = QgsTextFormat(); f.setSize(9); b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(1); f.setBuffer(b)
s.setFormat(f); l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)
layer('reticolo', 'Reticolo idrografico del codice (aste oltre 0.1 km2)',
      QgsLineSymbol.createSimple({'line_color': '31,95,191', 'line_width': '0.4'}))
layer('bacini', 'Bacini degli attraversamenti',
      QgsFillSymbol.createSimple({'color': '230,85,13,30', 'outline_color': '230,85,13', 'outline_width': '0.5'}))
for nome, url in (('Google Satellite', 'https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}'),
                  ('Google Maps', 'https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}'),
                  ('OpenStreetMap', 'https://tile.openstreetmap.org/{z}/{x}/{y}.png')):
    r = QgsRasterLayer(f'type=xyz&url={url}&zmax=20&zmin=0', nome, 'wms'); prj.addMapLayer(r, False)
    root.addLayer(r).setItemVisibilityChecked(nome == 'Google Satellite')
print(prj.write(os.path.join(cart, 'output_codice_livello2.qgs')))
