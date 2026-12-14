"""
Progetto QGIS dei ponti esclusi dal livello 2 (esclusi.gpkg creato da esclusi_gis_csv.py): sfondo Google Satellite
(acceso), Google Maps e OpenStreetMap; un segnalibro per ponte (raggruppati per punto della revisione).
Uso (PyQGIS): python progetto_esclusi.py <cartella con il gpkg> [nome del gpkg senza estensione, default esclusi]
"""
import os
import sys

from qgis.core import (QgsApplication, QgsBookmark, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,
                       QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol, QgsPalLayerSettings, QgsProject, QgsRasterLayer,
                       QgsRectangle, QgsReferencedRectangle, QgsRendererCategory, QgsTextBufferSettings, QgsTextFormat,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)

app = QgsApplication([], False); app.initQgis()
cart = os.path.abspath(sys.argv[1]); NOME = sys.argv[2] if len(sys.argv) > 2 else 'esclusi'
g = os.path.join(cart, NOME + '.gpkg')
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


l = layer('punto_codice', 'Ponti scartati: punto usato dal codice (attributi: motivazione, aree, CdA, azione, stato)')
l.setRenderer(QgsCategorizedSymbolRenderer('Stato', [
    QgsRendererCategory(v, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': c, 'size': '4.5', 'outline_color': 'black'}), e)
    for v, c, e in (('escluso', '227,26,28', 'escluso'), ('in sospeso', '255,212,0', 'in sospeso (decisione del revisore)'))]))
etichette(l, 'Etichetta', 10)
l = layer('punto_corretto', 'Punto sull\'asta corretta (109, 196: coordinate del CSV definitivo)',
          QgsMarkerSymbol.createSimple({'name': 'diamond', 'color': '255,212,0', 'size': '5', 'outline_color': 'black'}))
etichette(l, 'Etichetta', 10, '#003c8f')
layer('ponte_database', 'Ponte nel database (coordinata iniziale - finale)',
      QgsLineSymbol.createSimple({'line_color': '255,0,255', 'line_width': '1.0', 'line_style': 'dash'}))
layer('reticolo', 'Reticolo del codice (aste oltre 0.1 km2)',
      QgsLineSymbol.createSimple({'line_color': '31,95,191', 'line_width': '0.5'}))
l = layer('bacini', 'Bacini (codice e asta corretta)')
cats = [QgsRendererCategory(v, QgsFillSymbol.createSimple({'color': c + ',35', 'outline_color': c, 'outline_width': '0.8'}), v)
        for v, c in (('bacino del codice (database)', '230,85,13'),
                     ('bacino dell\'asta corretta (rilancio)', '142,68,173'))]
l.setRenderer(QgsCategorizedSymbolRenderer('Tipo', cats)); etichette(l, 'Etichetta', 9)
for nome, url in (('Google Satellite', 'https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}'),
                  ('Google Maps', 'https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}'),
                  ('OpenStreetMap', 'https://tile.openstreetmap.org/{z}/{x}/{y}.png')):
    r = QgsRasterLayer(f'type=xyz&url={url}&zmax=20&zmin=0', nome, 'wms'); prj.addMapLayer(r, False)
    root.addLayer(r).setItemVisibilityChecked(nome == 'Google Satellite')
bm = prj.bookmarkManager()
lin = QgsVectorLayer(f'{g}|layername=ponte_database', 't', 'ogr')
cor = QgsVectorLayer(f'{g}|layername=punto_corretto', 'c', 'ogr')
for f in QgsVectorLayer(f'{g}|layername=punto_codice', 's', 'ogr').getFeatures():
    i = int(f['ID'])
    p = f.geometry().asPoint(); e = QgsRectangle(p.x() - 250, p.y() - 250, p.x() + 250, p.y() + 250)
    for lay in (lin, cor):
        for t in lay.getFeatures(f'"ID" = {i}'):
            b = t.geometry().boundingBox(); b.grow(150); e.combineExtentWith(b)
    k = QgsBookmark(); k.setName(f"{i} - {f['Categoria']} ({f['Stato']})"); k.setGroup(f"punto {f['Punto']}")
    k.setExtent(QgsReferencedRectangle(e, prj.crs())); bm.addBookmark(k)
print(prj.write(os.path.join(cart, NOME + '.qgs')), len(bm.bookmarks()))
