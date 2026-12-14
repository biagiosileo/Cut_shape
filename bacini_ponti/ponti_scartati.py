"""
Pacchetto dei ponti scartati dal livello 2 (10 ponti: 8 esclusi, 82 e 90 in sospeso), ID originali 1-212.
  Ponti_scartati.xlsx    un solo foglio con lo stesso formato del database di livello 2 (colonne, intestazioni,
                         formattazione, formule) con le righe originali dei ponti scartati, piu' le colonne della
                         revisione: punto, categoria, motivazione, area dell'asta corretta, CdA idraulica, azione, stato.
                         Righe in sospeso (82, 90) evidenziate in giallo.
  ponti_scartati.gpkg    copia di esclusi.gpkg (vedi esclusi_gis_csv.py); il progetto QGIS si crea con
                         progetto_esclusi.py <cartella> ponti_scartati
  ponte_NNN.png          copia delle immagini di esclusi_gis
Uso: python ponti_scartati.py <Database.xlsx originale> <Ponti_esclusi.xlsx> <cartella esclusi_gis> <cartella uscita>
"""
import os
import shutil
import sys
from copy import copy

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, PatternFill
from openpyxl.utils import get_column_letter

dbx, escx, gis, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
E = pd.read_excel(escx).set_index('ID')
ESC = set(E.index)
assert len(ESC) == 10
A_ASTA = {109: 6.636, 196: 87.0, 174: 22.253}  # area dell'asta corretta (rilancio del codice / bacino del report)
GIALLO = 'FFF2CC'

wb = load_workbook(dbx)
for n in wb.sheetnames[1:]:
    del wb[n]
ws = wb.worksheets[0]
ws.title = 'Ponti scartati'
via = []
for r in range(2, ws.max_row + 1):
    v = ws.cell(r, 1).value
    try:
        i = int(v)
    except (TypeError, ValueError):
        continue
    if i not in ESC:
        via.append(r)
for r in reversed(via):
    ws.delete_rows(r)
h = [c.value for c in ws[1]]
cAJ = h.index('LARGHEZZA ALVEO INCISO (m)') + 1; cAK = cAJ + 1
fr, ost, cr = h.index('fattore di restringimento') + 1, h.index('area ostruzione/area non ostruita') + 1, h.index('Cr %') + 1
LJ, LK, LO = get_column_letter(cAJ), get_column_letter(cAK), get_column_letter(ost)
righe = {}
for r in range(2, ws.max_row + 1):
    if isinstance(ws.cell(r, 1).value, (int, float)):
        righe[int(ws.cell(r, 1).value)] = r
        ws.cell(r, fr).value = f'=({LK}{r}/{LJ}{r})*100'
        ws.cell(r, ost).value = f'={LK}{r}/({LJ}{r}-{LK}{r})'
        ws.cell(r, cr).value = f'={LO}{r}*100'
assert set(righe) == ESC, set(righe) ^ ESC

NUOVE = [('Punto della revisione', 12, lambda i: int(E.loc[i, 'Punto della revisione'])),
         ('Categoria dello scarto', 26, lambda i: E.loc[i, 'Categoria']),
         ('Motivazione dello scarto', 80, lambda i: E.loc[i, 'Motivazione']),
         ('Area dell\'asta corretta (km2)', 14, lambda i: A_ASTA.get(i)),
         ('CdA idraulica nel database', 14, lambda i: E.loc[i, 'CdA idraulica nel database']),
         ('CdA idraulica rivalutata', 18, lambda i: E.loc[i, 'CdA idraulica rivalutata']),
         ('Azione richiesta', 50, lambda i: E.loc[i, 'Azione richiesta']),
         ('Stato', 12, lambda i: E.loc[i, 'Stato'])]
c0 = ws.max_column + 1
mod = ws.cell(1, c0 - 1)
for k, (t, w, f) in enumerate(NUOVE):
    c = c0 + k
    x = ws.cell(1, c, t)
    x.font, x.border, x.fill, x.alignment = copy(mod.font), copy(mod.border), copy(mod.fill), copy(mod.alignment)
    ws.column_dimensions[get_column_letter(c)].width = w
    for i, r in righe.items():
        v = f(i)
        y = ws.cell(r, c, None if (isinstance(v, float) and pd.isna(v)) else v)
        ref = ws.cell(r, c0 - 1)
        y.font, y.border = copy(ref.font), copy(ref.border)
        y.alignment = Alignment(wrap_text=True, vertical='top')
for i, r in righe.items():
    if E.loc[i, 'Stato'] == 'in sospeso':
        for c in [1] + list(range(c0, c0 + len(NUOVE))):
            ws.cell(r, c).fill = PatternFill('solid', fgColor=GIALLO)
wb.active = 0
fx = os.path.join(out, 'Ponti_scartati.xlsx')
wb.save(fx)

shutil.copy(os.path.join(gis, 'esclusi.gpkg'), os.path.join(out, 'ponti_scartati.gpkg'))
for f in sorted(os.listdir(gis)):
    if f.startswith('ponte_') and f.endswith('.png'):
        shutil.copy(os.path.join(gis, f), os.path.join(out, f))
print(fx, len(righe), 'ponti:', sorted(righe), '| in sospeso:', sorted(i for i in ESC if E.loc[i, 'Stato'] == 'in sospeso'))
