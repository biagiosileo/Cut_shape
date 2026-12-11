"""
Database di livello 2 dopo la revisione, step 2: punti 1, 2, 3 e 4 chiusi, punto 5 in corso. Tre fogli:
  "Legenda e statistiche"  classi di compatibilita' ed esito della revisione (un colore per significato)
  "Ponti esclusi"          elenco dei ponti esclusi dal livello 2 con motivazione (da aggiornare dopo il punto 5)
  "Database (livello 2)"   database originale; esclusi con le variabili del codice tolte; refusi corretti (58, 164)
                           senza colore di classe; cella ID colorata per esito
Uso: python database_revisione_step2.py <Database.xlsx originale> <situazioni_dubbie_212.csv (v4)> <out.xlsx>
"""
import sys

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

dbx, csv, out = sys.argv[1:4]
T = pd.read_csv(csv).set_index('ID')
BUONI = [124, 151, 116, 103, 129, 106, 104, 44, 200, 85, 102, 117, 118, 19, 72, 204, 77, 143, 83, 73]
REFUSI = {58: ('58.26 km2 nel foglio di lavoro idraulico (SAL I), 58.10 km2 dal codice; il 2.63 del database e\' l\'area '
               'di un altro ponte (2.636 km2) copiata per errore. CdA idraulica calcolata con l\'area corretta: invariata.'),
          164: ('217.56 km2 nel report (par. 6.2.6), 215.64 km2 dal codice; lo 0.75 del database e\' un refuso. Franco con '
                'lo schema sponda + 0.5 m, indipendente dall\'area; CdA idraulica invariata.')}
ESCLUSI = [  # ID, categoria, motivazione, CdA idraulica database, CdA idraulica rivalutata, azione
    (13, 'canale di bonifica', 'canale non rappresentato nel DEM: area del codice 4.09 km2 contro 18.06 della relazione; '
     'franco dalle fasce PAI (foglio di lavoro)', None, None, 'nessuna analisi morfologica: dati di livello 1'),
    (154, 'canale di bonifica', 'come il 13 (stessa relazione, 18.6 km2; codice 4.09 km2)', None, None,
     'nessuna analisi morfologica: dati di livello 1'),
    (15, 'canale di bonifica', 'canale artificiale di scolo (foglio di lavoro: circa 13.3 km2, codice 4.00 km2); area '
     'della relazione assente nel database', None, None, 'nessuna analisi morfologica: dati di livello 1'),
    (14, 'sezione non rappresentabile', 'sezione del codice a 204 m dal ponte; area della relazione assente', None, None,
     'verificare la posizione del ponte'),
    (155, 'sezione non rappresentabile', 'Ponte sul Dosso, canale (foglio di lavoro: 21.17 km2, perimetrazione); sezione '
     'del codice a 127 m dal ponte, zona con buco del DEM riempito', None, None, 'nessuna analisi morfologica: dati di '
     'livello 1'),
    (174, 'errori nel report', 'area 6.83 km2 errata nel report: il bacino disegnato (pag. 26) coincide con quello del '
     'codice (22.25 km2); nella scheda Wa = 26.1 m e Wa,l = 16.2 m (lunghezza del ponte e ds) invece di 30.22 e 6.88 m: '
     'restringimento 22.8% invece di 62%, pericolosita\' per erosione generalizzata Media invece di Alta; quota intradosso '
     'indicata come 329 m e 328.1 m; per le spalle a = doppio dell\'aggetto, non larghezza delle pile', 'MEDIO-ALTA',
     'MEDIO-ALTA (classi intermedie da correggere)', 'correggere il report e i dati di erosione nel database'),
    (196, 'ramo troncato nel report', 'il bacino del report (0.83 km2) e\' solo l\'affluente: il ponte e\' sul Torrente '
     'Bilioso, 87.0 km2. Ricalcolo con la geometria del report (Forti 505 m3/s, moto uniforme, Ks tarato 17.9): tirante '
     '3.61 m, franco -0.62 m, pericolosita\' per sormonto Alta (Alta anche con Ks 25-35)', 'MEDIA',
     'MEDIO-ALTA (stimata)', 'ricalcolo dell\'ispettore: sormonto con 87 km2 ed erosione alle spalle'),
    (82, 'multi-asta', 'viadotto di 1.26 km: sotto il ponte l\'asta principale (6.56 km2, relazione 6.4) e un fosso '
     'separato (0.19 km2) piu\' due affluenti; classe compatibile', None, None, 'in sospeso: valutazione del revisore'),
    (90, 'multi-asta', 'sotto il ponte l\'asta principale (195.7 km2, relazione 191.5) e un fosso (0.96 km2) che si unisce '
     'sotto il ponte; classe compatibile', None, None, 'in sospeso: valutazione del revisore'),
]
DA_COMPLETARE = [98, 107, 108, 109, 111]
ESC = {e[0]: e for e in ESCLUSI}
tutti = BUONI + list(REFUSI) + list(ESC) + DA_COMPLETARE
assert len(tutti) == len(set(tutti)) == 36 and set(tutti) == set(T.index[T.Segnalato == 'si'])
C_REF, C_ESC, C_DAC = 'C6E0B4', 'F4B6B6', 'F8CBAD'

wb = load_workbook(dbx)
for n in wb.sheetnames[1:]:
    del wb[n]
ws = wb.worksheets[0]
ws.title = 'Database (livello 2)'
h = [c.value for c in ws[1]]
c0 = h.index('Area bacino calcolata (km2)') + 1
c1 = h.index('Distanza di aggancio al reticolo (m)') + 1
nessuno = PatternFill(fill_type=None)
n = 0
for r in range(2, ws.max_row + 1):
    try:
        i = int(ws.cell(r, 1).value)
    except (TypeError, ValueError):
        continue
    n += 1
    col = C_ESC if i in ESC else C_REF if i in REFUSI else C_DAC if i in DA_COMPLETARE else None
    if col:
        ws.cell(r, 1).fill = PatternFill('solid', fgColor=col); ws.cell(r, 1).font = Font(bold=True)
    if i in ESC:
        for c in range(c0, c1 + 1):
            ws.cell(r, c).value = None; ws.cell(r, c).fill = nessuno
    if i in REFUSI:
        for c in range(c0, c1 + 1):
            ws.cell(r, c).fill = nessuno
assert n == 212

# foglio dei ponti esclusi
d = pd.read_excel(dbx).set_index('Unnamed: 0')
E = wb.create_sheet('Ponti esclusi', 1)
hdr = ['ID', 'SP', 'km', 'Nome opera', 'Categoria di esclusione', 'Motivazione', 'A relazione (km2)', 'A codice (km2)',
       'CdA idraulica nel database', 'CdA idraulica rivalutata', 'Azione richiesta']
for k, t in enumerate(hdr, 1):
    x = E.cell(1, k, t); x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
    x.alignment = Alignment(wrap_text=True, vertical='center')
A_cod = dict(T.A_calcolata_km2); A_cod[196] = 87.0
for r, (i, cat, mot, cda_db, cda_new, az) in enumerate(ESCLUSI, 2):
    rel = pd.to_numeric(d.loc[i, 'SUPERFICIE BACINO (km2)'], errors='coerce')
    vals = [i, d.loc[i, 'NUOVA NUMERAZIONE'], d.loc[i, 'Progressiva km'],
            None if str(d.loc[i, 'Nome opera']).strip() in ('-', 'nan') else d.loc[i, 'Nome opera'], cat, mot,
            None if pd.isna(rel) else float(rel), round(float(A_cod[i]), 3),
            cda_db or str(d.loc[i, 'CdA\nIdraulica']).strip(), cda_new or 'non rivalutata', az]
    for k, v in enumerate(vals, 1):
        x = E.cell(r, k, v); x.alignment = Alignment(wrap_text=True, vertical='top')
    E.row_dimensions[r].height = 75 if len(mot) > 200 else 45
for k, w in enumerate([6, 7, 9, 18, 20, 70, 11, 11, 13, 18, 30], 1):
    E.column_dimensions[get_column_letter(k)].width = w
E.freeze_panes = 'B2'
E.cell(len(ESCLUSI) + 3, 1, 'Elenco da aggiornare dopo il punto 5 (98, 107, 108, 109, 111). Per gli esclusi il foglio '
       'Database (livello 2) conserva l\'ID e i dati di ispezione (livello 1); le variabili del codice sono tolte.')
E.page_setup.orientation = 'landscape'; E.sheet_properties.pageSetUpPr.fitToPage = True
E.page_setup.fitToWidth, E.page_setup.fitToHeight = 1, 0

# legenda
L = wb.create_sheet('Legenda e statistiche', 0)
r = 1


def riga(vals, fill=None, bold=False, hgt=None):
    global r
    for k, v in enumerate(vals, 1):
        x = L.cell(r, k, v); x.alignment = Alignment(wrap_text=True, vertical='top'); x.font = Font(bold=bold)
        if fill:
            x.fill = PatternFill('solid', fgColor=fill)
    if hgt:
        L.row_dimensions[r].height = hgt
    r += 1


ids = lambda s: ', '.join(map(str, sorted(s)))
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
L.cell(r, 1, 'Esito della revisione (colore della cella ID nel foglio Database)').font = Font(bold=True, size=12); r += 1
riga(['Colore', 'Esito', 'Significato', 'N. ponti', 'ID'], bold=True)
riga(['nessuno', 'buono', 'ponte verificato: area e sezione accettate (punto 1)', len(BUONI), ids(BUONI)])
riga(['verde', 'refuso corretto', 'area della relazione errata nel database; vale l\'area corretta; CdA idraulica '
      'invariata (punto 2)', len(REFUSI), ids(REFUSI)], C_REF, hgt=30)
riga(['rosso', 'escluso dal livello 2', 'variabili del codice tolte; motivazione nel foglio Ponti esclusi (punti 2, 3 e 4)',
      len(ESC), ids(ESC)], C_ESC, hgt=30)
riga(['arancio', 'da completare', 'scelta dell\'asta in corso (punto 5)', len(DA_COMPLETARE), ids(DA_COMPLETARE)], C_DAC)
riga(['', 'totale segnalati', '', len(tutti), ''], bold=True)
r += 1
note = ['Refusi corretti: 58 area corretta 58.26 km2 (foglio di lavoro idraulico; codice 58.10); 164 area corretta 217.56 '
        'km2 (report; codice 215.64). La colonna SUPERFICIE BACINO non e\' modificata; il colore di classe e\' tolto dalle '
        'colonne del codice.',
        'Compatibili con piu\' aste sotto il ponte (10, 31, 37, 57, 62, 74, 78, 79, 84, 94, 146, 162, 190): buoni; area del '
        'codice e relazione sull\'asta principale; aste in piu\' documentate nel progetto QGIS a parte.',
        'Pendenze in % (il codice le calcola in m/m). Per i ponti 21 e 190 la classe usa l\'area della relazione corretta per '
        'il refuso (13.33 e 2.167 km2).']
for t in note:
    L.cell(r, 1, t).alignment = Alignment(wrap_text=True, vertical='top')
    L.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5); L.row_dimensions[r].height = 45; r += 1
for k, w in enumerate([11, 26, 62, 9, 60], 1):
    L.column_dimensions[get_column_letter(k)].width = w
L.page_setup.orientation = 'landscape'; L.sheet_properties.pageSetUpPr.fitToPage = True
L.page_setup.fitToWidth, L.page_setup.fitToHeight = 1, 0
wb.move_sheet(E, offset=1 - wb.index(E))
wb.active = 0
wb.save(out)
print(out)
