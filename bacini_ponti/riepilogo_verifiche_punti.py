"""
Riepilogo delle verifiche con la procedura del manuale sui ponti da verificare (un punto per asta sotto il ponte):
area, perimetro, lunghezza del percorso piu' lungo e pendenza media della verifica e del codice, con la lettura
dell'attraversamento.
Uso: python riepilogo_verifiche_punti.py <cartella verifiche> <punti.csv> <codice_tutti.csv> <situazioni_dubbie_212.csv>
        <out.xlsx>
"""
import json
import os
import sys

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

cart, f_punti, f_cod, f_tab, out = sys.argv[1:6]
P = pd.read_csv(f_punti)
C = pd.read_csv(f_cod); C['ID'] = C.ID.astype(int); C = C.set_index('ID')
T = pd.read_csv(f_tab).set_index('ID')
CODICE = {(107, 'a'): 107, (107, 'b'): 10702, (107, 'c'): 10703, (108, 'a'): 108, (108, 'b'): 10801,
          (109, 'a'): 109, (109, 'b'): 10901, (111, 'a'): 111, (111, 'b'): 11101, (98, 'a'): 98}
LETTURA = {
    107: 'Il ponte e\' sulla confluenza tra un ramo di 0.74 km2 e un canale di 7.16 km2 (7.91 km2 a valle della '
         'confluenza). La relazione (0.72 km2) e\' sul ramo. Se il ponte scavalca il canale, l\'area va riferita '
         'al canale (7.16 o 7.91 km2 a seconda che il ponte sia a monte o a valle della confluenza).',
    108: 'Sotto il ponte passano un ramo di 0.28 km2 e un canale di 9.46 km2 a 11 m. La relazione (0.27 km2) e\' sul '
         'ramo. Se il ponte scavalca il canale, l\'area di riferimento e\' 9.46 km2.',
    109: 'Sotto il ponte passano un fosso di 0.26 km2 e un canale di 6.64 km2 a 18 m. La relazione (0.31 km2) e\' sul '
         'fosso. Se il ponte scavalca il canale, l\'area di riferimento e\' 6.64 km2.',
    111: 'La sezione del codice e\' sul torrente (15.79 km2, relazione 14.5) a 81 m dal punto del database; nel punto del '
         'database c\'e\' solo un fosso di 0.14 km2. Va confermato che il ponte scavalca il torrente.',
    98: 'La sezione del codice (0.107 km2, relazione 0.10) e\' a 165 m dal ponte del database. Sul tracciato KML del '
        'ponte il corso d\'acqua con accumulo massimo e\' un fosso di 0.075 km2. Va confermata la posizione del ponte.',
}
rows = []
for _, r in P.iterrows():
    i, s = int(r.ID), r.sigla
    m = json.load(open(os.path.join(cart, f'ID{i}', 'qgis', f'punto_{s}', f'p{i}{s}_misure.json')))
    L = (m['LMAX'] - m['LSEZ']) / 1000
    c = C.loc[CODICE[(i, s)]] if (i, s) in CODICE else None
    a_c = c.A_km2 if c is not None else None
    rows.append([i, s, r.descrizione, T.A_relazione_km2[i], round(m['A'], 4), a_c,
                 round(100 * (m['A'] - a_c) / a_c, 1) if a_c else None,
                 round(m['P'], 2), c.Basin_Perimeter_km if c is not None else None,
                 round(L, 3), c.Longest_flow_length_km if c is not None else None,
                 round(m['S'], 4), c.S if c is not None else None, m['tocca_bordo']])
hdr = ['ID', 'Punto', 'Asta verificata', 'A relazione (km2)', 'A verifica (km2)', 'A codice (km2)',
       'Diff. A verifica-codice (%)', 'P verifica (km)', 'P codice (km)', 'L verifica (km)', 'L codice (km)',
       'S verifica (m/m)', 'S codice (m/m)', 'Bacino al bordo']
wb = Workbook(); ws = wb.active; ws.title = 'Riepilogo'
for k, h in enumerate(hdr, 1):
    x = ws.cell(1, k, h); x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
    x.alignment = Alignment(wrap_text=True, vertical='center')
rr = 2
prima = None
for row in rows:
    if row[0] != prima and prima is not None:
        rr += 1
    prima = row[0]
    for k, v in enumerate(row, 1):
        x = ws.cell(rr, k, None if (isinstance(v, float) and pd.isna(v)) else v)
        x.alignment = Alignment(wrap_text=True, vertical='top')
    rr += 1
for k, w in enumerate([6, 6, 44, 11, 11, 11, 11, 9, 9, 9, 9, 9, 9, 9], 1):
    ws.column_dimensions[get_column_letter(k)].width = w
ws.freeze_panes = 'A2'
w2 = wb.create_sheet('Lettura')
w2.cell(1, 1, 'ID').font = Font(bold=True); w2.cell(1, 2, 'Lettura dell\'attraversamento').font = Font(bold=True)
for k, i in enumerate([107, 108, 109, 111, 98], 2):
    w2.cell(k, 1, i).alignment = Alignment(vertical='top')
    w2.cell(k, 2, LETTURA[i]).alignment = Alignment(wrap_text=True, vertical='top'); w2.row_dimensions[k].height = 48
w2.cell(8, 1, 'Note').font = Font(bold=True)
note = ['Procedura del manuale (passi A0-B7, stessi algoritmi QGIS/GRASS) eseguita con script PyQGIS e controllata; '
        'il punto del ponte e\' scelto sul tracciato del ponte, uno per ogni asta che passa sotto. Se la cella del '
        'punto drena meno della soglia si usa la cella adiacente con accumulo massimo (come l\'aggancio del codice).',
        'Valori del codice: codice invariato nello stesso punto. 98 punto b: fosso sotto 0.1 km2, non calcolato dal '
        'codice.',
        'L e S possono differire dal codice sulle zone piatte (instradamento del flusso diverso), come previsto dal '
        'manuale; l\'area e\' il confronto principale.']
for k, t in enumerate(note, 9):
    x = w2.cell(k, 1, t); x.alignment = Alignment(wrap_text=True, vertical='top')
    w2.merge_cells(start_row=k, start_column=1, end_row=k, end_column=2); w2.row_dimensions[k].height = 45
w2.column_dimensions['A'].width = 8; w2.column_dimensions['B'].width = 110
wb.save(out)
for row in rows:
    print(row[:7])
