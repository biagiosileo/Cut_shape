"""
Foglio di raccolta delle decisioni per il punto 5 (scelta dell'asta sotto il ponte: 98, 107, 108, 109, 111): alternative
con area (verificata con la procedura del manuale), confronto con la relazione, larghezza d'alveo della scheda contro
quella attesa per l'area (relazione area-larghezza ricavata dai 179 ponti compatibili del database), proposta e colonna
"Scelta" da compilare.
Uso: python raccolta_punto5.py <Database.xlsx> <situazioni_dubbie_212.csv> <out.xlsx>
"""
import sys

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

dbx, f_tab, out = sys.argv[1:4]
d = pd.read_excel(dbx).set_index('Unnamed: 0')
T = pd.read_csv(f_tab).set_index('ID')
W = pd.to_numeric(d['LARGHEZZA ALVEO INCISO (m)'], errors='coerce')
A = T.A_calcolata_km2
ok = (T.Classe == 'compatibile') & (W > 0) & (A > 0) & (~T.index.isin([98, 107, 108, 109, 111]))
b, a = np.polyfit(np.log(A[ok]), np.log(W[ok]), 1)
s = (np.log(W[ok]) - (a + b * np.log(A[ok]))).std()


def classe(ar, rel):
    p = 100 * (ar - rel) / rel
    return p, ('compatibile' if abs(p) <= 15 else 'quasi compatibile' if abs(p) <= 25 or (abs(ar - rel) <= 0.1 and abs(p) <= 50)
               else 'non compatibile')


ALT = {107: [('ramo (sezione del codice)', 0.744, 0), ('canale a monte della confluenza', 7.160, 18),
             ('canale a valle della confluenza', 7.906, 7)],
       108: [('ramo (sezione del codice)', 0.282, 0), ('canale', 9.457, 11)],
       109: [('fosso (sezione del codice)', 0.262, 0), ('canale', 6.637, 18)],
       111: [('torrente (sezione del codice)', 15.789, 0), ('fosso nel punto del database', 0.138, 89)],
       98: [('sezione del codice (a 165 m dal ponte del database)', 0.107, 0),
            ('fosso sul tracciato KML del viadotto', 0.075, 176)]}
PROP = {107: ('ramo (sezione del codice)', 'alta', 'alveo inciso di 1.53 m e intradosso a 1.7 m: compatibili solo con il '
              'ramo piccolo; il canale (7-8 km2) avrebbe un alveo atteso di circa 17 m. Coerente con la relazione.'),
        108: ('canale', 'media', 'alveo inciso di 14.65 m e luce di 18.9 m: coerenti con il canale (alveo atteso 19 m), '
              'larghi per il ramo da 0.28 km2 (atteso 5 m). Se confermato, l\'area della relazione (0.27) e\' un refuso.'),
        109: ('da decidere con le foto', 'bassa', 'alveo inciso di 9.75 m: a meta\' tra il fosso (atteso 5 m) e il canale '
              '(atteso 17 m); la scheda non permette di scegliere.'),
        111: ('torrente (sezione del codice)', 'alta', 'alveo inciso di 32 m con 9.4 m di pile in alveo: compatibile con il '
              'torrente (atteso 23 m), non con il fosso da 0.14 km2 (atteso 4 m). Coerente con la relazione.'),
        98: ('fosso sul tracciato KML del viadotto', 'media', 'viadotto di 148 m a 3 campate su un versante (pendenza 20%), '
             'alveo non rilevato: il corso d\'acqua sotto il viadotto e\' il fosso sul tracciato (0.075 km2, -25% dalla '
             'relazione, quasi compatibile); la sezione del codice e\' 165 m fuori dal ponte. Da confermare la posizione '
             'del ponte.')}
hdr = ['ID', 'Opera (SP, km)', 'A relazione (km2)', 'Alveo inciso scheda (m)', 'Luce totale (m)', 'Alternativa',
       'A verificata (km2)', 'Distanza dalla sezione del codice (m)', 'Differenza dalla relazione (%)',
       'Classe con la relazione', 'Alveo atteso per l\'area (m)', 'Proposta', 'Affidabilita\'', 'Motivo',
       'Scelta (da compilare)', 'Note']
wb = Workbook(); ws = wb.active; ws.title = 'Punto 5'
for k, h in enumerate(hdr, 1):
    x = ws.cell(1, k, h); x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
    x.alignment = Alignment(wrap_text=True, vertical='center')
r = 2
for i in [107, 108, 109, 111, 98]:
    rel = T.A_relazione_km2[i]
    r0 = r
    for nome, ar, dist in ALT[i]:
        p, c = classe(ar, rel)
        att = np.exp(a + b * np.log(ar))
        vals = [i, f"{d.loc[i, 'NUOVA NUMERAZIONE']} km {d.loc[i, 'Progressiva km']}", rel,
                None if np.isnan(W[i]) else W[i], d.loc[i, 'LUCE TOT (SPALLA/SPALLA - m)'], nome, ar, dist, round(p, 1), c,
                f'{att:.0f} ({att / np.exp(s):.0f}-{att * np.exp(s):.0f})']
        for k, v in enumerate(vals, 1):
            x = ws.cell(r, k, v); x.alignment = Alignment(wrap_text=True, vertical='top')
            if nome == PROP[i][0] and k >= 6:
                x.fill = PatternFill('solid', fgColor='E2EFDA')
        r += 1
    for k, v in enumerate(PROP[i], 12):
        ws.cell(r0, k, v).alignment = Alignment(wrap_text=True, vertical='top')
        ws.merge_cells(start_row=r0, start_column=k, end_row=r - 1, end_column=k)
    for k in (15, 16):
        ws.cell(r0, k).fill = PatternFill('solid', fgColor='FFF2CC')
        ws.merge_cells(start_row=r0, start_column=k, end_row=r - 1, end_column=k)
    for k in (1, 2, 3, 4, 5):
        ws.merge_cells(start_row=r0, start_column=k, end_row=r - 1, end_column=k)
    for rr in range(r0, r):
        ws.row_dimensions[rr].height = 42
    r += 0
for k, w in enumerate([6, 14, 10, 10, 9, 30, 10, 12, 11, 15, 13, 24, 11, 55, 22, 25], 1):
    ws.column_dimensions[get_column_letter(k)].width = w
ws.freeze_panes = 'B2'
ws.page_setup.orientation = 'landscape'
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
n = wb.create_sheet('Metodo')
for k, t in enumerate([
        'Aree: verificate con la procedura del manuale (QGIS/GRASS) su un punto per ogni asta sotto il ponte; coincidono '
        'con il codice entro lo 0.3% (108 ramo: 4%).',
        f'Alveo atteso: larghezza dell\'alveo inciso stimata dall\'area con la relazione W = {np.exp(a):.2f} x A^{b:.2f} '
        f'(W in m, A in km2), ricavata dai {int(ok.sum())} ponti compatibili del database con larghezza rilevata '
        f'(correlazione {np.corrcoef(np.log(A[ok]), np.log(W[ok]))[0, 1]:.2f}); tra parentesi l\'intervallo che contiene '
        'circa due ponti su tre.',
        'Proposta: alternativa piu\' coerente con la scheda d\'ispezione (larghezza dell\'alveo, luce, pile in alveo) e con '
        'la posizione del ponte. Righe in verde: alternativa proposta. Colonna Scelta: da compilare in revisione, '
        'confermando con foto d\'ispezione o satellite (progetto aste_ponti.qgs, segnalibri punto 5).',
        'Se la scelta cade su un\'asta diversa da quella della relazione (es. 108 canale), la relazione ha un refuso e il '
        'ponte va trattato come i refusi del punto 2 (area del codice corretta, CdA idraulica da aggiornare).'], 1):
    x = n.cell(k, 1, t); x.alignment = Alignment(wrap_text=True, vertical='top'); n.row_dimensions[k].height = 48
n.column_dimensions['A'].width = 120
wb.save(out)
print(out, f'W = {np.exp(a):.2f} A^{b:.2f}')
