"""
Database dopo la revisione con il responsabile dei ponti (versione 8), due fogli, un colore per ogni significato.
  "Legenda e statistiche"  classi di compatibilita' (colori originali del database) ed esito della revisione dei
                           36 ponti segnalati
  "Database (livello 2)"   database originale dei 212 ponti con:
                           - refusi (58, 164, 174, 196): vale l'area del codice; tolto il colore di classe dalle
                             colonne del codice; per il 196 le variabili sono quelle dell'asta principale sotto il
                             ponte (87.0 km2, codice invariato nell'incrocio del tracciato, punto 19601)
                           - esclusi dal livello 2 (13, 154, 15, 14, 155): ID conservato, colonne del codice vuote
                           - cella ID colorata per esito (refuso, escluso, multi-asta, da verificare); buoni senza colore
Uso: python database_revisione_v8.py <Database.xlsx originale> <situazioni_dubbie_212.csv (v4)>
        <parametri morfologici.csv degli incroci> <out.xlsx>
"""
import sys

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

dbx, csv, f_inc, out = sys.argv[1:5]
T = pd.read_csv(csv).set_index('ID')
ESITI = [
    ('buono', None, 'ponte verificato: area e sezione accettate',
     [124, 151, 116, 103, 129, 106, 104, 44, 200, 85, 102, 117, 118, 19, 72, 204, 77, 143, 83, 73]),
    ('refuso nel database iniziale', 'C6E0B4', 'l\'area della relazione e\' un refuso: vale l\'area del codice',
     [58, 164, 174, 196]),
    ('escluso dal livello 2', 'F4B6B6', 'canale di bonifica o sezione non rappresentabile dal DEM: ID e dati di '
     'livello 1 conservati, variabili del codice tolte', [13, 154, 15, 14, 155]),
    ('multi-asta', 'D9C3E9', 'sotto il ponte passano piu\' aste', [82, 90]),
    ('da verificare manualmente', 'F8CBAD', 'area da confrontare con la realta\': verifica con la procedura del '
     'manuale, con attenzione alla scelta del punto del ponte', [98, 109, 108, 107, 111]),
]
tutti = [i for e in ESITI for i in e[3]]
assert len(tutti) == len(set(tutti)) == 36 and set(tutti) == set(T.index[T.Segnalato == 'si'])
ESITO = {i: e for e in ESITI for i in e[3]}

M = pd.read_csv(f_inc)
m196 = M[M.ID.astype(int) == 19601].iloc[0]
# colonne del codice nel database (nell'ordine del database) e valori del 196 sull'asta principale
V196 = [m196.A_km2, round(m196.S * 100, 2), m196.AE_m, m196.Relief_m, m196.Longest_flow_length_km,
        m196.Basin_Perimeter_km, m196.Curve_Number_mean, m196.Form_factor_FF, m196.Melton_relative_relief,
        m196.Hypsometric_integral, m196.Elongation_ratio, m196.Shape_factor, m196.Compactness, m196.Circularity,
        m196.Relief_Ratio, m196.Relative_relief, round(m196.Cell_Slope * 100, 2),
        round(m196.Reach_Slope_Centered * 100, 2), m196.Reach_Length_Centered_m,
        'si' if str(m196.Reach_Slope_Centered_is_fallback).lower() == 'true' else 'no',
        f'{m196.Latitude:.6f}°, {m196.Longitude:.6f}°', m196.Snap_Distance_m]

wb = load_workbook(dbx)
for n in wb.sheetnames[1:]:
    del wb[n]
ws = wb.worksheets[0]
ws.title = 'Database (livello 2)'
h = [c.value for c in ws[1]]
c0 = h.index('Area bacino calcolata (km2)') + 1
c1 = h.index('Distanza di aggancio al reticolo (m)') + 1
assert c1 - c0 + 1 == len(V196)
nessuno = PatternFill(fill_type=None)
n = 0
for r in range(2, ws.max_row + 1):
    try:
        i = int(ws.cell(r, 1).value)
    except (TypeError, ValueError):
        continue
    n += 1
    if i not in ESITO:
        continue
    nome, col = ESITO[i][0], ESITO[i][1]
    if col:
        ws.cell(r, 1).fill = PatternFill('solid', fgColor=col); ws.cell(r, 1).font = Font(bold=True)
    if nome == 'escluso dal livello 2':
        for c in range(c0, c1 + 1):
            ws.cell(r, c).value = None; ws.cell(r, c).fill = nessuno
    if nome == 'refuso nel database iniziale':
        for c in range(c0, c1 + 1):
            ws.cell(r, c).fill = nessuno
        if i == 196:
            for k, v in enumerate(V196):
                ws.cell(r, c0 + k).value = v.item() if hasattr(v, 'item') else v
assert n == 212

L = wb.create_sheet('Legenda e statistiche', 0)
r = 1


def riga(vals, fill=None, bold=False, h=None):
    global r
    for k, v in enumerate(vals, 1):
        x = L.cell(r, k, v); x.alignment = Alignment(wrap_text=True, vertical='top'); x.font = Font(bold=bold)
        if fill:
            x.fill = PatternFill('solid', fgColor=fill)
    if h:
        L.row_dimensions[r].height = h
    r += 1


def ids(sel):
    return ', '.join(map(str, sorted(sel)))


L.cell(r, 1, 'Compatibilita\' con l\'area della relazione (colori originali delle colonne del codice)').font = \
    Font(bold=True, size=12); r += 1
riga(['Colore', 'Classe', 'Criterio', 'N. ponti', 'ID'], bold=True)
for col, c, crit, f in [('bianco', 'compatibile', 'differenza entro il 15%', None),
                        ('celeste', 'quasi compatibile', 'differenza entro il 25%, oppure entro 0.1 km2 e il 50% '
                         '(bacini piccoli)', 'BDD7EE'),
                        ('giallo', 'non compatibile', 'oltre le soglie precedenti', 'FFF2CC'),
                        ('grigio', 'senza area relazione', 'area della relazione assente nel database', 'D9D9D9')]:
    sel = T.index[T.Classe == c]
    riga([col, c, crit, len(sel), 'tutti gli altri' if c == 'compatibile' else ids(sel)], f)
riga(['', 'totale', '', len(T), ''], bold=True)
r += 1
L.cell(r, 1, 'Esito della revisione dei 36 ponti segnalati (colore della cella ID nel foglio Database)').font = \
    Font(bold=True, size=12); r += 1
riga(['Colore', 'Esito', 'Significato', 'N. ponti', 'ID'], bold=True)
nomi = {None: 'nessuno', 'C6E0B4': 'verde', 'F4B6B6': 'rosso', 'D9C3E9': 'viola', 'F8CBAD': 'arancio'}
for nome, col, sig, sel in ESITI:
    riga([nomi[col], nome, sig, len(sel), ids(sel)], col, h=30 if len(sig) > 70 else None)
riga(['', 'totale', '', len(tutti), ''], bold=True)
r += 1
note = ['Refusi: per 58, 164 e 174 l\'area del codice e\' quella dell\'unica asta sotto il ponte (58.10, 215.64, 22.25 '
        'km2); per il 196 l\'area della relazione (0.83 km2) e\' quella di un affluente troncato: vale l\'asta principale '
        'sotto il ponte, 87.0 km2, e le variabili del codice sono state sostituite con quelle calcolate dal codice '
        'invariato in quel punto. Il colore di classe e\' tolto dalle colonne del codice.',
        'Esclusi dal livello 2 (13, 154, 15 canali di bonifica; 14, 155 sezione da verificare): l\'ID e i dati di '
        'ispezione (livello 1) restano; le variabili del codice sono vuote.',
        'La colonna SUPERFICIE BACINO non e\' modificata. Pendenze in % (il codice le calcola in m/m). Per i ponti 21 e '
        '190 la classe usa l\'area della relazione corretta per il refuso (13.33 e 2.167 km2).']
for t in note:
    L.cell(r, 1, t).alignment = Alignment(wrap_text=True, vertical='top')
    L.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5); L.row_dimensions[r].height = 45; r += 1
for k, w in enumerate([11, 28, 62, 9, 52], 1):
    L.column_dimensions[get_column_letter(k)].width = w
L.page_setup.orientation = 'landscape'
L.sheet_properties.pageSetUpPr.fitToPage = True
L.page_setup.fitToWidth, L.page_setup.fitToHeight = 1, 0
wb.active = 0
wb.save(out)
print(out)
