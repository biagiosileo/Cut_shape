"""
Tre file dopo la revisione completa (punti 1-5):
  Database_livello2.xlsx   foglio "Legenda e statistiche" e foglio "Database (livello 2)": database originale senza
                           i ponti esclusi (ID originali 1-212 invariati); cella ID colorata: verde refuso corretto
                           (58, 164), lilla asta verificata con il report (punto 5: 98, 107, 108, 111); colonna finale
                           "Note revisione"
  Ponti_esclusi.xlsx       elenco dei ponti esclusi dal livello 2 con motivazione, aree, CdA idraulica e azione
  Resoconto_punto5.xlsx    verifica dell'asta sotto il ponte per 98, 107, 108, 109, 111 (report, ricalcolo, esito)
Uso: python database_livello2_punto5.py <Database.xlsx originale> <situazioni_dubbie_212.csv> <cartella uscita>
"""
import os
import sys

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

dbx, csv, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
T = pd.read_csv(csv).set_index('ID')
D = pd.read_excel(dbx).set_index('Unnamed: 0')
VERDE, LILLA = 'C6E0B4', 'E4DFEC'
REFUSI = {58: 'area nel database 2.63 km2 (errore di copiatura); la relazione e il calcolo idraulico usano 58.26 km2, '
              'codice 58.10 km2. CdA idraulica invariata (MEDIA)',
          164: 'area nel database 0.75 km2; la relazione (par. 6.2.6) usa 217.56 km2, codice 215.64 km2. Franco da sponda '
               '+ 0.50 m (1.33 m), invariato. CdA idraulica invariata (MEDIO-ALTA)'}
PUNTO5 = {
    98: 'report (SP103 km 129+200, pag. 26-28): canale effimero, viadotto non interferente con l\'alveo, CdA idraulica '
        'BASSA. Sezione del codice (0.107 km2) a 165 m dal viadotto; fosso sotto il tracciato 0.075 km2; con entrambe '
        'le aree la portata resta trascurabile (Forti 1.05-1.50 m3/s). CdA idraulica invariata (BASSA)',
    107: 'report (SP3 km 22+250, pag. 26-28): il ponte scavalca il ramo da 0.72 km2 (codice 0.744). Il canale di bonifica '
         '(7.16 km2) scorre a NE della strada e non la attraversa: nel codice il DEM a 5 m lo fa passare sotto la strada '
         '(artefatto). Confluenza subito a valle: possibile rigurgito non considerato dal metodo. CdA idraulica invariata (MEDIA)',
    108: 'report (SP3 km 23+010, pag. 25-27): il ponte scavalca il ramo da 0.27 km2 (codice 0.27). Il canale da 9.18 km2 '
         'del codice deriva dallo stesso artefatto del 107. Franco -0.19 m gia\' in pericolosita\' Alta: CdA idraulica '
         'invariata (MEDIO-ALTA) con qualunque asta',
    111: 'report (SP3 km 28+900, pag. 25-28): il ponte scavalca il torrente (14.5 km2, codice 15.79, alveo 32 m). Le '
         'coordinate del database cadono a 16 m da un fosso laterale (0.138 km2). Nel foglio di lavoro la portata e\' '
         'divisa a meta\' con il ponte 110 (28+770). CdA idraulica invariata (MEDIO-ALTA, decisa dall\'erosione)',
}
ESCLUSI = [
    # (ID, punto, categoria, motivazione, CdA rivalutata, azione, stato)
    (13, 3, 'canale di bonifica', 'canale non rappresentato nel DEM: bacino calcolato (4.09 km2) incompleto rispetto alla '
     'relazione (18.06 km2)', '-', 'area da rete dei canali del consorzio di bonifica', 'escluso'),
    (154, 3, 'canale di bonifica', 'come il 13 (relazione 18.6 km2, calcolo 4.09 km2)', '-',
     'area da rete dei canali del consorzio di bonifica', 'escluso'),
    (15, 3, 'canale di bonifica', 'canale artificiale di scolo in pianura costiera; area della relazione assente nel database '
     '(foglio di lavoro idraulico: circa 13.3 km2) contro 4.00 km2 del codice', '-',
     'area da rete dei canali del consorzio di bonifica', 'escluso'),
    (14, 3, 'sezione non rappresentabile dal DEM', 'sezione di calcolo a 204 m dal ponte del database; area della relazione '
     'assente', '-', 'verificare posizione del ponte', 'escluso'),
    (155, 3, 'canale di bonifica', 'Ponte sul Dosso (canale); sezione a 127 m dal ponte del database, zona con buco del DEM '
     'riempito', '-', 'area da rete dei canali del consorzio di bonifica', 'escluso'),
    (174, 2, 'errori nel report di ispezione', 'area 6.83 km2 errata nel report (il bacino disegnato a pag. 26 coincide con '
     'quello del codice, 22.25 km2); Wa,l = 16.2 m e Wa = 26.1 m errati (note: 6.88 e 30.22 m): restringimento 22.8% '
     'invece di 62%, pericolosita\' erosione generalizzata Media invece di Alta; quota intradosso 329 m o 328.1 m; a = 8.1 m '
     'riferito a pile assenti', 'MEDIO-ALTA (invariata)', 'correggere il report (par. 2.1.2, 3.1, 6.2.3, 6.2.6, 6.2.7, '
     '6.2.8, 6.3.3) e il database', 'escluso'),
    (196, 2, 'ramo troncato nel report: cambia la CdA idraulica', 'il bacino del report (0.83 km2) e\' l\'affluente: il ponte '
     'scavalca il Torrente Bilioso, 87.0 km2. Con Forti 505 m3/s invece di 7.84, tirante 3.61 m contro 2.99 m liberi: '
     'franco -0.62 m, pericolosita\' sormonto Alta invece di Bassa', 'da MEDIA a MEDIO-ALTA (stima)',
     'rifare par. 6.2.6 con 87 km2 e rivalutare l\'erosione alle spalle; correggere la nota (186.13 m, -0.59 m)', 'escluso'),
    (82, 4, 'multi-asta', 'viadotto di 1.26 km: asta principale 6.56 km2 (relazione 6.4) e fosso separato da 0.19 km2 sotto '
     'il ponte', '-', 'decisione del revisore sulla valutazione visiva', 'in sospeso'),
    (90, 4, 'multi-asta', 'asta principale 195.7 km2 (relazione 191.5) e fosso da 0.96 km2 che confluisce sotto il ponte',
     '-', 'decisione del revisore sulla valutazione visiva', 'in sospeso'),
    (109, 5, 'ramo troncato nel report: cambia la CdA idraulica', 'il bacino del report (0.31 km2) e\' solo il triangolo a '
     'SW del ponte: il ponte scavalca il canale rettilineo che drena i versanti a sud, 6.64 km2 (alveo 9.75 m, 2.80 m tra '
     'fondo e intradosso). Con Forti 60.0 m3/s invece di 2.91, tirante 1.82-1.93 m: franco 0.87-0.98 m invece di 2.25 m, '
     'pericolosita\' sormonto Medio-Alta invece di Bassa', 'da MEDIA a MEDIO-ALTA (stima)',
     'rifare par. 6.2.3 e 6.2.6 con 6.64 km2 e aggiornare il database', 'escluso'),
]
A_COD = {196: 87.0, 109: 6.636}  # area dell'asta corretta quando differisce dalla sezione del codice nel database
ID_ESC = [e[0] for e in ESCLUSI]

# ------------------------------------------------------------------ database di livello 2
wb = load_workbook(dbx)
for n in wb.sheetnames[1:]:
    del wb[n]
ws = wb.worksheets[0]
ws.title = 'Database (livello 2)'
da_togliere = []
for r in range(2, ws.max_row + 1):
    try:
        i = int(ws.cell(r, 1).value)
    except (TypeError, ValueError):
        continue
    if i in ID_ESC:
        da_togliere.append(r)
    elif i in REFUSI:
        ws.cell(r, 1).fill = PatternFill('solid', fgColor=VERDE); ws.cell(r, 1).font = Font(bold=True)
        # con l'area corretta della relazione il ponte e' compatibile: niente colore di classe sulle colonne del codice
        c0 = [x.value for x in ws[1]].index('Area bacino calcolata (km2)') + 1
        for c in range(c0, ws.max_column + 1):
            ws.cell(r, c).fill = PatternFill(fill_type=None)
    elif i in PUNTO5:
        ws.cell(r, 1).fill = PatternFill('solid', fgColor=LILLA); ws.cell(r, 1).font = Font(bold=True)
for r in reversed(da_togliere):
    ws.delete_rows(r)
# le formule di restringimento usano riferimenti alla stessa riga: dopo l'eliminazione vanno riscritte
h = [c.value for c in ws[1]]
cAJ = h.index('LARGHEZZA ALVEO INCISO (m)') + 1; cAK = cAJ + 1
fr, ost, cr = h.index('fattore di restringimento') + 1, h.index('area ostruzione/area non ostruita') + 1, h.index('Cr %') + 1
LJ, LK, LO = get_column_letter(cAJ), get_column_letter(cAK), get_column_letter(ost)
n_db = 0
for r in range(2, ws.max_row + 1):
    if isinstance(ws.cell(r, 1).value, (int, float)):
        n_db += 1
        ws.cell(r, fr).value = f'=({LK}{r}/{LJ}{r})*100'
        ws.cell(r, ost).value = f'={LK}{r}/({LJ}{r}-{LK}{r})'
        ws.cell(r, cr).value = f'={LO}{r}*100'
assert n_db == 212 - len(ID_ESC), n_db
cn = ws.max_column + 1
x = ws.cell(1, cn, 'Note revisione'); x.font = Font(bold=True); x.alignment = Alignment(wrap_text=True, vertical='top')
ws.column_dimensions[get_column_letter(cn)].width = 80
for r in range(2, ws.max_row + 1):
    i = ws.cell(r, 1).value
    if isinstance(i, (int, float)) and int(i) in {**REFUSI, **PUNTO5}:
        x = ws.cell(r, cn, {**REFUSI, **PUNTO5}[int(i)]); x.alignment = Alignment(wrap_text=True, vertical='top')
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
inc = [i for i in T.index if i not in ID_ESC]
L.cell(r, 1, f'Database di livello 2: {len(inc)} ponti (esclusi {len(ID_ESC)}: vedi Ponti_esclusi.xlsx)').font = \
    Font(bold=True, size=12); r += 2
L.cell(r, 1, 'Compatibilita\' con l\'area della relazione (colori originali delle colonne del codice)').font = Font(bold=True); r += 1
riga(['Colore', 'Classe', 'Criterio', 'N. ponti', 'ID'], bold=True)
Ti = T.loc[inc].copy()
A_CORR = {58: 58.26, 164: 217.56}  # area della relazione corretta (foglio di lavoro idraulico, report par. 6.2.6)
for i, a in A_CORR.items():
    Ti.loc[i, 'Classe'] = 'compatibile' if abs(100 * (Ti.A_calcolata_km2[i] - a) / a) <= 15 else Ti.Classe[i]
for col, c, crit, f in [('bianco', 'compatibile', 'differenza entro il 15%', None),
                        ('celeste', 'quasi compatibile', 'differenza entro il 25%, oppure entro 0.1 km2 e il 50%', 'BDD7EE'),
                        ('giallo', 'non compatibile', 'oltre le soglie precedenti', 'FFF2CC'),
                        ('grigio', 'senza area relazione', 'area della relazione assente nel database', 'D9D9D9')]:
    sel = Ti.index[Ti.Classe == c]
    riga([col, c, crit, len(sel), 'tutti gli altri' if c == 'compatibile' else ids(sel)], f)
riga(['', 'totale', '', len(Ti), ''], bold=True)
r += 1
L.cell(r, 1, 'Stato dopo la revisione (colore della cella ID nel foglio Database)').font = Font(bold=True); r += 1
riga(['Colore', 'Stato', 'Significato', 'N. ponti', 'ID'], bold=True)
riga(['nessuno', 'buono', 'ponte verificato, nessuna azione', len(inc) - len(REFUSI) - len(PUNTO5), 'tutti gli altri'])
riga(['verde', 'refuso corretto', 'area della relazione errata nel database; area corretta confermata dalla relazione; CdA '
      'idraulica invariata', len(REFUSI), ids(REFUSI)], VERDE, hgt=30)
riga(['lilla', 'asta verificata (punto 5)', 'asta sotto il ponte verificata con il report di ispezione; area '
      'compatibile e CdA idraulica invariata', len(PUNTO5), ids(PUNTO5)], LILLA, hgt=30)
r += 1
note = [f'58: {REFUSI[58]}.', f'164: {REFUSI[164]}.'] + [f'{i}: {t}.' for i, t in PUNTO5.items()] + [
        'Classi: per 58 e 164 si usa l\'area della relazione corretta (58.26 e 217.56 km2), quindi sono compatibili. '
        'La colonna SUPERFICIE BACINO non e\' modificata; le colonne del codice riportano l\'area corretta. ID originali 1-212.',
        'Pendenze in % (il codice le calcola in m/m). Per 21 e 190 la classe usa l\'area della relazione corretta per il refuso '
        '(13.33 e 2.167 km2).']
for t in note:
    L.cell(r, 1, t).alignment = Alignment(wrap_text=True, vertical='top')
    L.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5); L.row_dimensions[r].height = 48; r += 1
for k, w in enumerate([11, 26, 60, 9, 50], 1):
    L.column_dimensions[get_column_letter(k)].width = w
L.page_setup.orientation = 'landscape'
wb.active = 0
f1 = os.path.join(out, 'Database_livello2.xlsx'); wb.save(f1)

# ------------------------------------------------------------------ elenco degli esclusi
E = Workbook(); es = E.active; es.title = 'Ponti esclusi'
hdr = ['ID', 'SP', 'km', 'Nome opera', 'Punto della revisione', 'Categoria', 'Motivazione', 'A relazione (km2)',
       'A codice (km2)', 'CdA idraulica nel database', 'CdA idraulica rivalutata', 'Azione richiesta', 'Stato']
for k, t in enumerate(hdr, 1):
    x = es.cell(1, k, t); x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
    x.alignment = Alignment(wrap_text=True, vertical='center')
for n, (i, p, cat, mot, cda, az, st) in enumerate(sorted(ESCLUSI, key=lambda e: (e[1], e[0])), 2):
    a_cod = A_COD.get(i, T.A_calcolata_km2[i])
    vals = [i, D.loc[i, 'NUOVA NUMERAZIONE'], D.loc[i, 'Progressiva km'], D.loc[i, 'Nome opera'], p, cat, mot,
            D.loc[i, 'SUPERFICIE BACINO (km2)'], round(float(a_cod), 3), str(D.loc[i, 'CdA\nIdraulica']).strip(), cda, az, st]
    for k, v in enumerate(vals, 1):
        x = es.cell(n, k, None if (isinstance(v, float) and pd.isna(v)) else v)
        x.alignment = Alignment(wrap_text=True, vertical='top')
        if st == 'in sospeso':
            x.fill = PatternFill('solid', fgColor='FFF2CC')
for k, w in enumerate([6, 8, 9, 20, 10, 24, 70, 11, 11, 12, 16, 40, 11], 1):
    es.column_dimensions[get_column_letter(k)].width = w
es.freeze_panes = 'B2'
es.page_setup.orientation = 'landscape'
es.sheet_properties.pageSetUpPr.fitToPage = True
es.page_setup.fitToWidth, es.page_setup.fitToHeight = 1, 0
nt = E.create_sheet('Note')
for k, t in enumerate(['Punti della revisione: 2 = refusi sull\'area (174, 196 esclusi perche\' il report va corretto o la '
                       'CdA idraulica cambia; 58 e 164 restano nel livello 2), 3 = canali di bonifica e sezioni non '
                       'rappresentabili, 4 = multi-asta in sospeso (righe in giallo).',
                       'Punto 5 (asta sotto il ponte, verificata con i report di ispezione): 98, 107, 108 e 111 restano '
                       'nel livello 2; 109 escluso perche\' la CdA idraulica cambia. Dettagli in Resoconto_punto5.xlsx.',
                       '109: CdA idraulica stimata con i dati del foglio di lavoro idraulico (sezione da DTM, intradosso '
                       '26.39 m, fondo 23.59 m, pendenza 0.75%), Ks tarato sul calcolo del report (29.5) e Forti con '
                       'coefficienti 2.25 e 0.5; franco 0.70-1.11 m per Ks tra 25 e 35. Con vulnerabilita\' Medio-Alta ed '
                       'esposizione Medio-Bassa (database) la CdA sormonto passa da Media a Medio-Alta.',
                       '196: CdA idraulica stimata con la geometria del report (intradosso 185.54 m, fondo 182.55 m, '
                       'pendenza 10%), sezione ricostruita e Ks tarato sul calcolo del report (17.9); pericolosita\' '
                       'sormonto Alta per Ks tra 18 e 35.',
                       'ID originali 1-212 del database.'], 1):
    x = nt.cell(k, 1, t); x.alignment = Alignment(wrap_text=True, vertical='top'); nt.row_dimensions[k].height = 40
nt.column_dimensions['A'].width = 120
f2 = os.path.join(out, 'Ponti_esclusi.xlsx'); E.save(f2)
print(f1, n_db, 'ponti'); print(f2, len(ESCLUSI), 'esclusi')

# ------------------------------------------------------------------ resoconto del punto 5
R = Workbook(); rs = R.active; rs.title = 'Resoconto punto 5'
hdr = ['ID', 'SP', 'km', 'Report (pagine)', 'A relazione (km2)', 'Alternative del codice (km2)', 'Asta sotto il ponte',
       'Evidenze', 'Dati di sormonto del report', 'Ricalcolo', 'CdA idraulica report / database', 'CdA idraulica dopo la verifica',
       'Esito']
RES = [
    (98, 'SP103 km 129+200 (pag. 26-28)', 0.1, 'sezione del codice 0.107 (165 m dal viadotto); fosso sotto il tracciato 0.075',
     'fosso effimero sotto il viadotto', 'canale effimero attivo solo con le piogge; viadotto con campate da 49 m e luce '
     '147 m giudicato non interferente (par. 5.1.2.3 Circolare 2019)', 'Forti (3.25 e 1) Q 1.40 m3/s; Gauckler-Strickler Ks '
     '20, pendenza 20%: tirante 0.15 m', 'con 0.075 o 0.107 km2 Q 1.05-1.50 m3/s: non interferenza confermata', 'BASSA / BASSA',
     'BASSA (invariata)', 'resta nel livello 2'),
    (107, 'SP3 km 22+250 (pag. 26-28)', 0.72, 'ramo 0.744; canale a monte 7.16; canale a valle 7.91', 'ramo da 0.72 km2',
     'il bacino del report coincide con il ramo 0.744 del codice; nell\'ortofoto il canale meandriforme arriva da nord sul '
     'lato NE della strada e prosegue verso SE senza attraversarla; nel codice il DEM non coglie il rilevato e il canale '
     'passa sotto la strada (artefatto); alveo 1.53 m interrito', 'intradosso 28.49 m, fondo 26.79 m, tirante 0.45 m, '
     'franco 1.25 m (Medio-Bassa)', 'non necessario (asta del report confermata); con il canale il franco sarebbe 0.0-0.44 m',
     'MEDIA / MEDIA', 'MEDIA (invariata)', 'resta nel livello 2; nota: confluenza con il canale subito a valle, possibile '
     'rigurgito'),
    (108, 'SP3 km 23+010 (pag. 25-27)', 0.27, 'ramo 0.266-0.275; canale 9.18; canale a valle 9.45', 'ramo da 0.27 km2',
     'il bacino del report e\' la valletta a SW; il canale da 9.18 km2 del codice contiene il canale del 107 portato sul '
     'lato SW della strada dallo stesso artefatto', 'intradosso 26.91 m, fondo 26.81 m (interrito), tirante 0.29 m, franco '
     '-0.19 m (Alta)', 'con il canale franco tra -1.0 e -1.6 m: pericolosita\' sempre Alta', 'MEDIO-ALTA / MEDIO-ALTA',
     'MEDIO-ALTA (invariata)', 'resta nel livello 2'),
    (109, 'SP3 km 23+730 (pag. 25-28)', 0.31, 'fosso 0.262; canale 6.64 (1 m dalla linea del ponte)', 'canale da 6.64 km2',
     'CTR e ortofoto: canale rettilineo che attraversa la SP3 da SW a NE al ponte, alimentato dai versanti a sud; il '
     'bacino del report e\' solo il triangolo a SW del ponte (troncato); alveo 9.75 m, 2.80 m tra fondo e intradosso',
     'intradosso 26.39 m, fondo 23.59 m, Q 2.91 m3/s, tirante 0.55 m, franco 2.25 m (Bassa)',
     'Forti 60.0 m3/s; Ks tarato 29.5: tirante 1.82-1.93 m, franco 0.87-0.98 m (Medio-Alta); 0.70-1.11 m per Ks 25-35',
     'MEDIA / MEDIA', 'MEDIO-ALTA (stima)', 'escluso dal livello 2'),
    (111, 'SP3 km 28+900 (pag. 25-28)', 14.5, 'torrente 15.79; fosso 0.138 (16 m dalle coordinate del database)',
     'torrente da 14.5 km2', 'ortofoto e CTR: il torrente attraversa la SP3 di sbieco al ponte; alveo 32 m, spalle in alveo '
     '9.4 m; foglio di lavoro: portata divisa a meta\' con il ponte 110 (28+770), stesso bacino', 'intradosso 14.5 m, fondo '
     '10.5 m, Q 62.08 m3/s (meta\'), tirante 1.75 m, franco 2.25 m (Bassa)', 'con la portata intera franco circa 1.35 m '
     '(Medio-Bassa): CdA sormonto ancora Media; la CdA e\' decisa dall\'erosione (localizzata Alta)',
     'MEDIO-ALTA / MEDIO-ALTA', 'MEDIO-ALTA (invariata)', 'resta nel livello 2; nota sulle coordinate'),
]
for k, t in enumerate(hdr, 1):
    x = rs.cell(1, k, t); x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
    x.alignment = Alignment(wrap_text=True, vertical='center')
for n, (i, rep_, arel, alt, asta, ev, sor, ric, cda0, cda1, esito) in enumerate(RES, 2):
    vals = [i, D.loc[i, 'NUOVA NUMERAZIONE'], D.loc[i, 'Progressiva km'], rep_, arel, alt, asta, ev, sor, ric, cda0, cda1, esito]
    for k, v in enumerate(vals, 1):
        x = rs.cell(n, k, v); x.alignment = Alignment(wrap_text=True, vertical='top')
        if i in ID_ESC:
            x.fill = PatternFill('solid', fgColor='FCE4D6')
for k, w in enumerate([6, 8, 9, 18, 10, 24, 16, 60, 34, 40, 14, 14, 24], 1):
    rs.column_dimensions[get_column_letter(k)].width = w
rs.freeze_panes = 'B2'
rs.page_setup.orientation = 'landscape'
rs.sheet_properties.pageSetUpPr.fitToPage = True
rs.page_setup.fitToWidth, rs.page_setup.fitToHeight = 1, 0
nt = R.create_sheet('Note')
for k, t in enumerate(['Esposizione per fenomeni idraulici: quella del database e dei report (Medio-Bassa per 107, 108, '
                       '109, 111), non modificata.',
                       'Metodo: Linee Guida 2020, tabelle 4.21-4.27 e 4.10; Forti con i coefficienti del foglio di lavoro '
                       'idraulico (2.25 e 0.5); Gauckler-Strickler in moto uniforme con Ks tarato per riprodurre il tirante '
                       'del report.',
                       'Asta sotto il ponte: confronto tra reticolo del codice (soglia 0.1 km2, DEM a 5 m) e immagini dei '
                       'report (CTR, ortofoto, bacino sotteso). Dove il DEM non coglie il rilevato stradale (107, 108) vale '
                       'l\'asta del report.',
                       'ID originali 1-212 del database.'], 1):
    x = nt.cell(k, 1, t); x.alignment = Alignment(wrap_text=True, vertical='top'); nt.row_dimensions[k].height = 40
nt.column_dimensions['A'].width = 120
f3 = os.path.join(out, 'Resoconto_punto5.xlsx'); R.save(f3)
print(f3, len(RES), 'ponti')
