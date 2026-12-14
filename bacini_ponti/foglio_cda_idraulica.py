"""
Foglio di calcolo della CdA idraulica (Linee Guida ponti 2020, par. 4.5 e Istruzioni operative ANSFISA) per i ponti con
refuso sull'area (58, 164, 174, 196): per ogni ponte una colonna con l'area della relazione e una con l'area del
codice. Sormonto: portata centennale dall'area (Forti o Gherardelli-Marchetti, oppure valore dato), tirante di moto
uniforme con Gauckler-Strickler (sezione trapezia, risolto per bisezione nel foglio Tirante), franco, Tab. 4.21,
vulnerabilita' Tab. 4.24, CdA Tab. 4.10. Erosione: Tab. 4.22, 4.25, 4.10 (generalizzata), Tab. 4.23, 4.26, 4.10
(localizzata), Tab. 4.27. CdA idraulica = la piu' alta tra sormonto ed erosione. Celle gialle: dati da compilare o
controllare con le relazioni di ispezione (precompilate dal database dove possibile).
Uso: python foglio_cda_idraulica.py <Database.xlsx> <parametri morfologici.csv> <parametri incroci.csv> <out.xlsx>
"""
import sys

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

dbx, f_cod, f_inc, out = sys.argv[1:5]
d = pd.read_excel(dbx).set_index('Unnamed: 0')
C = pd.read_csv(f_cod); C['ID'] = C.ID.astype(int); C = C.set_index('ID')
M = pd.read_csv(f_inc); M['ID'] = M.ID.astype(int); M = M.set_index('ID')
CL = ['Alta', 'Medio-Alta', 'Media', 'Medio-Bassa', 'Bassa']
GIALLO = PatternFill('solid', fgColor='FFF2CC'); GRIGIO = PatternFill('solid', fgColor='D9D9D9')
VERDE = PatternFill('solid', fgColor='E2EFDA'); AZZ = PatternFill('solid', fgColor='DDEBF7')
thin = Side(style='thin', color='A6A6A6'); BORDO = Border(left=thin, right=thin, top=thin, bottom=thin)
wb = Workbook()

# ------------------------------------------------------------------ tabelle delle Linee Guida
T = wb.active; T.title = 'Tabelle LG'
# Tab. 4.10: per pericolosita' (blocchi di 5 righe, ordine CL), righe vulnerabilita' (CL), colonne esposizione (CL)
A, MA, Me, MB, B = CL
T410 = {
    'Alta': [[A] * 5, [A, A, MA, MA, MA], [A, MA, MA, Me, Me], [MA, Me, Me, Me, Me], [MA, Me, Me, MB, MB]],
    'Medio-Alta': [[A] * 5, [A, MA, MA, MA, Me], [MA, MA, Me, Me, Me], [Me, Me, Me, MB, MB], [Me, Me, MB, MB, B]],
    'Media': [[A] * 5, [MA, MA, MA, Me, Me], [MA, Me, Me, Me, Me], [Me, Me, Me, MB, MB], [Me, Me, MB, B, B]],
    'Medio-Bassa': [[A] * 5, [MA, MA, Me, Me, Me], [MA, Me, Me, MB, MB], [Me, Me, MB, MB, B], [Me, MB, MB, B, B]],
    'Bassa': [[A] * 5, [MA, Me, Me, Me, MB], [Me, Me, Me, MB, B], [Me, Me, MB, B, B], [MB, MB, B, B, B]]}
T427 = [[A] * 5, [A, A, A, MA, MA], [A, A, MA, Me, Me], [A, MA, Me, MB, MB], [A, MA, Me, MB, B]]  # righe localizzata
T422 = [[A] * 5, [A, A, MA, MA, MA], [A, A, MA, Me, Me], [A, MA, Me, MB, MB], [A, MA, Me, MB, B]]  # righe Ca
CA = ['>35%', '25-35%', '15-25%', '10-15%', '<10%']; CG = ['>45%', '35-45%', '25-35%', '15-25%', '<15%']
T['A1'] = 'Tab. 4.10 - CdA in funzione di pericolosita\' (blocchi), vulnerabilita\' (righe) ed esposizione (colonne)'
T['A1'].font = Font(bold=True)
T['C2'] = 'Esposizione:'
for j, c in enumerate(CL):
    T.cell(2, 4 + j, c).font = Font(bold=True)
for k, p in enumerate(CL):
    for i, v in enumerate(CL):
        r = 3 + 5 * k + i
        T.cell(r, 1, p if i == 0 else None); T.cell(r, 2, f'pericolosita\' {p}' if i == 0 else None)
        T.cell(r, 3, v)
        for j in range(5):
            T.cell(r, 4 + j, T410[p][i][j])
R410 = '\'Tabelle LG\'!$D$3:$H$27'
T['J1'] = 'Tab. 4.27 - CdA erosione (righe: localizzata; colonne: generalizzata)'; T['J1'].font = Font(bold=True)
for j, c in enumerate(CL):
    T.cell(2, 11 + j, c).font = Font(bold=True)
for i, c in enumerate(CL):
    T.cell(3 + i, 10, c)
    for j in range(5):
        T.cell(3 + i, 11 + j, T427[i][j])
R427 = '\'Tabelle LG\'!$K$3:$O$7'
T['J10'] = 'Tab. 4.22 - pericolosita\' erosione generalizzata (righe: Ca; colonne: Cg)'; T['J10'].font = Font(bold=True)
for j, c in enumerate(CG):
    T.cell(11, 11 + j, c).font = Font(bold=True)
for i, c in enumerate(CA):
    T.cell(12 + i, 10, c)
    for j in range(5):
        T.cell(12 + i, 11 + j, T422[i][j])
R422 = '\'Tabelle LG\'!$K$12:$O$16'
T['J19'] = 'Ordine delle classi'; T['J19'].font = Font(bold=True)
for i, c in enumerate(CL):
    T.cell(20 + i, 10, c); T.cell(20 + i, 11, 5 - i)
for c in range(1, 16):
    T.column_dimensions[L(c)].width = 14
CLL = '{"Alta","Medio-Alta","Media","Medio-Bassa","Bassa"}'

# ------------------------------------------------------------------ dati dei ponti
PONTI = [58, 164, 174, 196]
A_cod = {i: C.A_km2[i] for i in PONTI}; A_cod[196] = M.A_km2[19601]
i_cod = {i: C.Reach_Slope_Centered[i] for i in PONTI}; i_cod[196] = M.Reach_Slope_Centered[19601]


def num(v):
    try:
        x = float(v)
        return None if pd.isna(x) else x
    except (TypeError, ValueError):
        return None


S = wb.create_sheet('CdA idraulica', 0)
righe = [  # (chiave, etichetta, tipo) tipo: 'in' dato da compilare (solo colonna prima), 'area', 'f' formula, 'h' titolo
    ('h1', 'SORMONTO - PERICOLOSITA\'', 'h'),
    ('A', 'Area del bacino S (km2)', 'area'),
    ('met', 'Metodo per la portata centennale (Forti, Gherardelli-Marchetti, Valore)', 'in'),
    ('fa', 'Forti: coefficiente a', 'in'), ('fb', 'Forti: coefficiente b', 'in'),
    ('q100', 'Gherardelli-Marchetti: contributo unitario q100 per S = 100 km2 (m3/s km2)', 'in'),
    ('qman', 'Portata data (m3/s), se metodo = Valore', 'in'),
    ('Q', 'Portata centennale Q (m3/s)', 'f'),
    ('b', 'Larghezza del fondo della sezione b (m)', 'in'), ('m', 'Scarpa delle sponde m (orizzontale/verticale; 0 = rettangolare)', 'in'),
    ('i', 'Pendenza del tratto i (m/m)', 'in'), ('ks', 'Coefficiente di Gauckler-Strickler Ks (m^1/3/s)', 'in'),
    ('hi', 'Distanza intradosso - fondo alveo (m)', 'in'),
    ('h', 'Tirante di moto uniforme h (m)', 'f'), ('F', 'Franco F = intradosso - h (m)', 'f'),
    ('Ps', 'Pericolosita\' sormonto (Tab. 4.21, corsi d\'acqua secondari)', 'f'),
    ('h2', 'SORMONTO - VULNERABILITA\' E CdA', 'h'),
    ('sed', 'Evidenza di accentuata deposizione di sedimenti o erosione d\'alveo (SI/NO)', 'in'),
    ('veg', 'Evidenza di trasporto di materiale vegetale di notevole dimensione (SI/NO)', 'in'),
    ('Vs', 'Vulnerabilita\' sormonto (Tab. 4.24)', 'f'),
    ('E', 'Esposizione (la stessa della CdA sismica)', 'in'),
    ('Cs', 'CdA sormonto (Tab. 4.10)', 'f'),
    ('h3', 'EROSIONE GENERALIZZATA', 'h'),
    ('ca', 'Fattore di restringimento dell\'alveo inciso Ca (%)', 'in'),
    ('cg', 'Fattore di restringimento golenale Cg (classe; <15% se golena assente)', 'in'),
    ('Pg', 'Pericolosita\' erosione generalizzata (Tab. 4.22)', 'f'),
    ('sup', 'Fondazioni superficiali (SI) o profonde (NO)', 'in'),
    ('abb', 'Evidenza di abbassamento generalizzato dell\'alveo (SI/NO)', 'in'),
    ('cur', 'Ponte in tratto con sensibile curvatura (SI/NO)', 'in'),
    ('Vg', 'Vulnerabilita\' erosione generalizzata (Tab. 4.25)', 'f'),
    ('Cg', 'CdA erosione generalizzata (Tab. 4.10)', 'f'),
    ('h4', 'EROSIONE LOCALIZZATA', 'h'),
    ('a', 'Larghezza pila a, o doppio dell\'aggetto della spalla (m)', 'in'),
    ('df', 'Profondita\' del piano di posa df (m; 2 se non nota)', 'in'),
    ('iel', 'IEL = ds/df con ds = 2a', 'f'),
    ('Pl', 'Pericolosita\' erosione localizzata (Tab. 4.23)', 'f'),
    ('det', 'Accumuli di detriti o materiale flottante a monte della pila (SI/NO)', 'in'),
    ('div', 'Tendenza dell\'alveo alla divagazione planimetrica (SI/NO)', 'in'),
    ('pro', 'Protezione al piede con briglia o soglia a valle (SI/NO)', 'in'),
    ('Vl', 'Vulnerabilita\' erosione localizzata (Tab. 4.26)', 'f'),
    ('Cl', 'CdA erosione localizzata (Tab. 4.10)', 'f'),
    ('h5', 'RISULTATO', 'h'),
    ('Ce', 'CdA erosione (Tab. 4.27)', 'f'),
    ('Ci', 'CdA IDRAULICA (la piu\' alta tra sormonto ed erosione)', 'f'),
    ('Cdb', 'CdA idraulica nel database', 'f'),
]
R = {k: 4 + n for n, (k, _, _) in enumerate(righe)}
S['A1'] = 'CdA idraulica dei ponti con refuso sull\'area: confronto tra area della relazione e area del codice'
S['A1'].font = Font(bold=True, size=13)
S['A2'] = 'Celle gialle: dati da compilare o controllare con la relazione di ispezione (valori iniziali dal database). ' \
          'Le colonne "area del codice" usano gli stessi dati, cambia solo l\'area.'
S['A3'] = 'Parametro'; S['A3'].font = Font(bold=True)
DBC = {'alv': 'LARGHEZZA ALVEO INCISO (m)', 'hi': 'DISTANZA INTRADOSSO DELL\'IMPALCATO DAL FONDO ALVEO (m)',
       'ca': 'fattore di restringimento', 'df': 'PROFONDITA\' PIANO DI POSA - df (m)',
       'cur': 'TRATTO CON SENSIBILE CURVATURA (si / no)', 'ero': 'PRESENZA DI FENOMENI EROSIVI O DI SCALZAMENTO (si / no)',
       'cda': 'CdA\nIdraulica'}
for n, (k, lab, t) in enumerate(righe):
    x = S.cell(R[k], 1, lab); x.alignment = Alignment(wrap_text=True, vertical='center')
    if t == 'h':
        x.font = Font(bold=True); x.fill = AZZ
dv_si = DataValidation(type='list', formula1='"SI,NO"', allow_blank=True)
dv_cl = DataValidation(type='list', formula1='"Alta,Medio-Alta,Media,Medio-Bassa,Bassa"', allow_blank=True)
dv_met = DataValidation(type='list', formula1='"Forti,Gherardelli-Marchetti,Valore"', allow_blank=True)
dv_cg = DataValidation(type='list', formula1='">45%,35-45%,25-35%,15-25%,<15%"', allow_blank=True)
for v in (dv_si, dv_cl, dv_met, dv_cg):
    S.add_data_validation(v)
col = 2
TIR = wb.create_sheet('Tirante')
TIR['A1'] = 'Gauckler-Strickler: Q = Ks A R^(2/3) i^(1/2), sezione trapezia (A = (b + m h) h, P = b + 2 h (1 + m^2)^0.5);' \
            ' tirante h risolto per bisezione tra 0 e 60 m (40 passi).'
for i in PONTI:
    for caso in ('prima', 'dopo'):
        c = L(col); p = L(col - 1) if caso == 'dopo' else c   # colonna con i dati (prima)
        S.cell(3, col, f'Ponte {i}\n{"area della relazione" if caso == "prima" else "area del codice"}').font = Font(bold=True)
        S.cell(3, col).alignment = Alignment(wrap_text=True, horizontal='center')
        alv = num(d.loc[i, DBC['alv']]); hi = num(d.loc[i, DBC['hi']]); ca = num(d.loc[i, DBC['ca']])
        dfv = num(d.loc[i, DBC['df']]) or 2
        ero = 'SI' if str(d.loc[i, DBC['ero']]).strip().lower() not in ('no', 'nan', '') else 'NO'
        cur = 'SI' if str(d.loc[i, DBC['cur']]).strip().lower().startswith('s') else 'NO'
        ini = {'met': 'Forti', 'fa': 3.25, 'fb': 1, 'b': alv, 'm': 0, 'i': round(float(i_cod[i]), 5) if float(i_cod[i]) > 0 else None, 'ks': 30, 'hi': hi,
               'sed': ero, 'veg': 'NO', 'ca': ca, 'cg': '<15%', 'sup': 'SI', 'abb': 'NO', 'cur': cur, 'df': dfv,
               'det': 'NO', 'div': 'NO', 'pro': 'NO'}
        for k, lab, t in righe:
            r = R[k]; cell = S.cell(r, col)
            if t == 'area':
                rel = num(d.loc[i, 'SUPERFICIE BACINO (km2)'])
                cell.value = rel if caso == 'prima' else round(float(A_cod[i]), 3)
            elif t == 'in':
                if caso == 'prima':
                    cell.value = ini.get(k); cell.fill = GIALLO
                else:
                    cell.value = f'=IF({p}{r}="","",{p}{r})'; cell.fill = GRIGIO
            elif t == 'f':
                cell.fill = VERDE
            cell.border = BORDO; cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            if t == 'in' and caso == 'prima':
                if k in ('sed', 'veg', 'sup', 'abb', 'cur', 'det', 'div', 'pro'):
                    dv_si.add(cell)
                elif k == 'E':
                    dv_cl.add(cell)
                elif k == 'met':
                    dv_met.add(cell)
                elif k == 'cg':
                    dv_cg.add(cell)
        g = lambda k: f'{c}{R[k]}'
        # portata
        S[g('Q')] = (f'=IF({g("A")}="","",IF({g("met")}="Forti",{g("A")}*({g("fa")}*500/({g("A")}+125)+{g("fb")}),'
                     f'IF({g("met")}="Gherardelli-Marchetti",IF({g("q100")}="","",{g("q100")}*({g("A")}/100)^(-1/3)*{g("A")}),'
                     f'IF({g("qman")}="","",{g("qman")}))))')
        # tirante: bisezione nel foglio Tirante (colonne a 4 per caso: lo, hi, mid, Qmid)
        t0 = 1 + 4 * (col - 2)
        lo_, hi_, mi_, qm_ = L(t0), L(t0 + 1), L(t0 + 2), L(t0 + 3)
        TIR.cell(2, t0, f'{i} {caso}').font = Font(bold=True)
        for kk, hh in enumerate(('min', 'max', 'medio', 'Q(medio)')):
            TIR.cell(3, t0 + kk, hh)
        ref = f"'CdA idraulica'!{c}"
        bb, mm, ii, kks, QQ = (f'{ref}{R["b"]}', f'{ref}{R["m"]}', f'{ref}{R["i"]}', f'{ref}{R["ks"]}', f'{ref}{R["Q"]}')
        for n in range(40):
            r = 4 + n
            if n == 0:
                TIR[f'{lo_}{r}'] = 0; TIR[f'{hi_}{r}'] = 60
            else:
                TIR[f'{lo_}{r}'] = f'=IF({qm_}{r - 1}<{QQ},{mi_}{r - 1},{lo_}{r - 1})'
                TIR[f'{hi_}{r}'] = f'=IF({qm_}{r - 1}<{QQ},{hi_}{r - 1},{mi_}{r - 1})'
            TIR[f'{mi_}{r}'] = f'=({lo_}{r}+{hi_}{r})/2'
            TIR[f'{qm_}{r}'] = (f'=IFERROR({kks}*(({bb}+{mm}*{mi_}{r})*{mi_}{r})*((({bb}+{mm}*{mi_}{r})*{mi_}{r})/'
                                f'({bb}+2*{mi_}{r}*SQRT(1+{mm}^2)))^(2/3)*SQRT({ii}),0)')
        S[g('h')] = (f'=IF(OR({g("Q")}="",{g("b")}="",{g("i")}="",{g("ks")}=""),"",ROUND(Tirante!{mi_}43,2))')
        S[g('F')] = f'=IF(OR({g("h")}="",{g("hi")}=""),"",ROUND({g("hi")}-{g("h")},2))'
        S[g('Ps')] = (f'=IF({g("F")}="","",IF({g("F")}<0.8,"Alta",IF({g("F")}<1,"Medio-Alta",IF({g("F")}<1.2,"Media",'
                      f'IF({g("F")}<1.5,"Medio-Bassa","Bassa")))))')
        nse = f'(({g("sed")}="SI")+({g("veg")}="SI"))'
        S[g('Vs')] = (f'=IF(OR({g("A")}="",{g("sed")}="",{g("veg")}=""),"",IF({g("A")}<100,IF({nse}>=1,"Alta","Medio-Alta"),'
                      f'IF({nse}=2,"Alta",IF({nse}=1,"Medio-Alta",IF({g("A")}<500,"Media","Bassa")))))')

        def t410(P, V):
            return (f'=IF(OR({P}="",{V}="",{g("E")}=""),"",INDEX({R410},(MATCH({P},{CLL},0)-1)*5+MATCH({V},{CLL},0),'
                    f'MATCH({g("E")},{CLL},0)))')
        S[g('Cs')] = t410(g('Ps'), g('Vs'))
        S[g('Pg')] = (f'=IF(OR({g("ca")}="",{g("cg")}=""),"",INDEX({R422},IF({g("ca")}>35,1,IF({g("ca")}>25,2,'
                      f'IF({g("ca")}>15,3,IF({g("ca")}>=10,4,5)))),MATCH({g("cg")},{{">45%","35-45%","25-35%","15-25%","<15%"}},0)))')
        S[g('Vg')] = (f'=IF(OR({g("sup")}="",{g("abb")}="",{g("cur")}=""),"",IF({g("sup")}="SI",'
                      f'CHOOSE(1+({g("abb")}="SI")+({g("cur")}="SI"),"Media","Medio-Alta","Alta"),'
                      f'IF(OR({g("abb")}="SI",{g("cur")}="SI"),"Medio-Bassa","Bassa")))')
        S[g('Cg')] = t410(g('Pg'), g('Vg'))
        S[g('iel')] = f'=IF(OR({g("a")}="",{g("df")}=""),"",ROUND(2*{g("a")}/{g("df")},2))'
        S[g('Pl')] = (f'=IF({g("iel")}="","",IF({g("iel")}>1.2,"Alta",IF({g("iel")}>1,"Medio-Alta",IF({g("iel")}>0.8,"Media",'
                      f'IF({g("iel")}>=0.6,"Medio-Bassa","Bassa")))))')
        S[g('Vl')] = (f'=IF(OR({g("sup")}="",{g("abb")}="",{g("det")}="",{g("div")}=""),"",IF({g("sup")}="SI",'
                      f'CHOOSE(MIN(3,1+({g("abb")}="SI")+({g("det")}="SI")+({g("div")}="SI")),"Media","Medio-Alta","Alta"),'
                      f'IF({g("pro")}="SI","Bassa","Medio-Bassa")))')
        S[g('Cl')] = t410(g('Pl'), g('Vl'))
        S[g('Ce')] = (f'=IF(OR({g("Cg")}="",{g("Cl")}=""),"",INDEX({R427},MATCH({g("Cl")},{CLL},0),MATCH({g("Cg")},{CLL},0)))')
        ordine = lambda x: f'IF({x}="",0,6-MATCH({x},{CLL},0))'
        S[g('Ci')] = (f'=IF(AND({g("Cs")}="",{g("Ce")}=""),"",INDEX({CLL},6-MAX({ordine(g("Cs"))},{ordine(g("Ce"))})))')
        S[g('Cdb')] = str(d.loc[i, DBC['cda']]).strip().title().replace('-B', '-B').replace('-A', '-A') if caso == 'prima' else ''
        S[g('Ci')].font = Font(bold=True)
        col += 1
S.column_dimensions['A'].width = 62
for c in range(2, col):
    S.column_dimensions[L(c)].width = 14
S.row_dimensions[3].height = 32
S.freeze_panes = 'B4'
N = wb.create_sheet('Note')
note = [
    'Fonti: Linee Guida ponti 2020 par. 4.5 e Istruzioni operative ANSFISA 4.5.1-4.5.4; Guida pratica ai rilievi per la CdA '
    'idraulica; Template L0-L1-L2 (esposizione idraulica = esposizione sismica).',
    'Area: colonna "area della relazione" = SUPERFICIE BACINO del database; colonna "area del codice" = area calcolata '
    '(196: asta principale sotto il ponte, 87.0 km2).',
    'Portata: Forti Q = S (a 500/(S+125) + b); Gherardelli-Marchetti Q = q100 (S/100)^(-1/3) S. I coefficienti iniziali '
    '(Forti a = 3.25, b = 1) sono solo indicativi: sostituirli con quelli usati nelle relazioni, oppure scegliere Valore e '
    'inserire la portata.',
    'Sezione e pendenza: valori iniziali dal database (larghezza dell\'alveo inciso, sezione rettangolare) e pendenza di '
    'tratto calcolata dal codice (58: negativa, da inserire); Ks = 30 indicativo. Sostituire con la sezione rilevata a monte del ponte e i parametri '
    'delle relazioni.',
    'Tab. 4.21 (corsi d\'acqua secondari) per il franco: tutti e 4 i ponti sono indicati come secondari. Per il 174 il '
    'database riporta le quote P2/P3: se il franco e\' stato calcolato da queste, l\'area non lo modifica.',
    'Vulnerabilita\': regola delle Istruzioni operative (condizioni senza "almeno" tranne la classe Alta; in caso di '
    'ambiguita\' la classe piu\' severa). Fondazioni profonde: classi Medio-Bassa o Bassa.',
    'Valori iniziali da controllare: sedimenti ed erosione dal campo "fenomeni erosivi" del database; fondazioni '
    'superficiali (df = 2 m, come da Istruzioni in mancanza di dati); materiale vegetale, abbassamento, detriti, '
    'divagazione e protezione al piede = NO; Cg = <15% (golena assente). Esposizione e larghezza delle pile da inserire.',
    'Ponte 196: i dati di ispezione (alveo 7.7 m) potrebbero riferirsi all\'affluente; da controllare prima del confronto.']
for k, t in enumerate(note, 1):
    x = N.cell(k, 1, t); x.alignment = Alignment(wrap_text=True, vertical='top'); N.row_dimensions[k].height = 45
N.column_dimensions['A'].width = 130
wb.save(out)
print(out)
