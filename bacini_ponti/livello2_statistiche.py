"""
Excel per le statistiche sul database di livello 2 (202 ponti, ID originali 1-212), ricavato dal database revisionato
senza modificarlo. Fogli:
  Dati        una riga per ponte, nomi di colonna brevi, numeri veri (punto decimale), celle vuote al posto di N.D.,
              campi composti separati, classi CdA anche come numero ordinale (1 Bassa ... 5 Alta), categorie uniformate
  Dizionario  per ogni colonna: significato, unita', fonte, valori
  Riepilogo   statistiche di partenza con formule (conteggi per classe, statistiche dei numeri, tabelle incrociate)
Uso: python livello2_statistiche.py <Database_livello2.xlsx revisionato> <situazioni_dubbie_212.csv> <file uscita .xlsx>
"""
import re
import sys

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

dbx, csv, out = sys.argv[1:4]
D = pd.read_excel(dbx, sheet_name='Database (livello 2)').set_index('Unnamed: 0')
T = pd.read_csv(csv).set_index('ID')
assert len(D) == 202
C = list(D.columns)


def col(parte):
    m = [c for c in C if c == parte] or [c for c in C if c.startswith(parte)]
    assert len(m) == 1, (parte, m)
    return D[m[0]]


def vuoto(v):
    return v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NA or v is pd.NaT


def testo(s):
    out = []
    for v in s.tolist():
        t = None if vuoto(v) else (re.sub(r'\s+', ' ', str(v)).strip() or None)
        out.append(None if t in ('N.D.', '-', '?', 'nan', None) else t)
    return pd.Series(out, index=s.index, dtype=object)


def num(s):
    def f(v):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return None
        if hasattr(v, 'hour') and not isinstance(v, (int, float)):  # 2,45 letto da Excel come 02:45:00
            return v.hour + v.minute / 100
        t = str(v).strip().replace(',', '.')
        m = re.fullmatch(r'(\d{1,2}):(\d{2}):00', t)
        if m:
            return int(m.group(1)) + int(m.group(2)) / 100
        try:
            return float(t)
        except ValueError:
            return None
    return s.astype('object').map(f)


def sino(s):
    return testo(s).map(lambda v: None if v is None else {'si': 'Si', 'no': 'No'}.get(v.lower(), v))


def coord(s):
    def f(v):
        n = re.findall(r'\d+\.\d+', str(v))
        return (float(n[0]), float(n[1])) if len(n) >= 2 else (None, None)
    p = s.map(f)
    return p.map(lambda x: x[0]), p.map(lambda x: x[1])


CLASSI = {'BASSA': 1, 'MEDIO-BASSA': 2, 'MEDIA': 3, 'MEDIO-ALTA': 4, 'ALTA': 5}
X = pd.DataFrame(index=D.index)
X['ID'] = D.index
X['Area_ateneo'] = testo(col('Area Assegnata'))
X['Strada'] = testo(col('NUOVA NUMERAZIONE'))
X['Strada_google_earth'] = testo(col('DENOMINAZIONE GOOGLE'))
X['Progressiva_km'] = testo(col('Progressiva'))
X['Progressiva_num_km'] = X.Progressiva_km.map(
    lambda v: None if v is None or not re.fullmatch(r'\d+\+\d+', v) else int(v.split('+')[0]) + int(v.split('+')[1]) / 1000)
X['Nome_opera'] = testo(col('Nome opera'))
X['Lat_inizio'], X['Lon_inizio'] = coord(col('Coordinate iniziali'))
X['Lat_fine'], X['Lon_fine'] = coord(col('Coordinate finali'))
ep = testo(col('Epoca di costruzione').astype(str))
X['Epoca_testo'] = ep
X['Epoca_anno'] = ep.map(lambda v: None if v is None else (int(re.search(r'\d{4}', v).group()) if re.search(r'\d{4}', v) else None))
X['Elaborati_progettuali'] = testo(col('Elaborati progettuali'))
X['N_campate'] = num(col('n. campate'))
X['Materiale_spalle'] = testo(col('MATERIALE SPALLE')).replace({'conglomarato coeso': 'conglomerato coeso'})
X['Materiale_pile'] = testo(col('MATERIALE PILE'))
X['Tipologia_spalle'] = testo(col('TIPOLOGIA SPALLE'))
X['Tipologia_pile'] = testo(col('TIPOLOGIA PILE'))
X['Geometria_sezione_pile'] = testo(col('GEOMETRIA SEZIONE PILE'))
X['Sezione_pile_piena_cava'] = testo(col('TIPOLOGIA SEZIONE PILE')).replace({'Piena (fusto)': 'Piena'})


def dim_pile(v):
    if v is None:
        return None, None
    righe = str(v).split('\n')
    r = next((x for x in righe if 'tot' in x), righe[0])  # pile a fusti: si usa l'ingombro totale
    parti = re.split(r'\s[x-]\s', re.sub(r'\(.*?\)', '', r.split(':')[-1]).strip())

    def v1(p):
        m = re.search(r'\d+(?:[.,]\d+)?', p)
        return float(m.group().replace(',', '.')) if m else None  # "?" resta vuoto
    if len(parti) == 1:
        x = v1(parti[0]); return x, x  # un solo valore: diametro o lato
    return v1(parti[0]), v1(parti[1])


dp = col('DIMENSIONI SEZIONE PILE').astype('object').where(col('DIMENSIONI SEZIONE PILE').notna(), None)
X['Pile_dimensioni_testo'] = testo(dp)
X['Pile_base_m'] = dp.map(lambda v: dim_pile(v)[0])
X['Pile_spessore_m'] = dp.map(lambda v: dim_pile(v)[1])


def minmax(v):
    if v is None or str(v).strip() in ('N.D.', 'nan'):
        return None, None
    n = [float(a.replace(' ', '').replace(',', '.')) for a in re.findall(r'\d+(?:[.,] ?\d+)?', str(v))]
    return (min(n), max(n)) if n else (None, None)


hp = col('ALTEZZA PILE').astype('object').where(col('ALTEZZA PILE').notna(), None)
X['Pile_altezza_min_m'] = hp.map(lambda v: minmax(v)[0])
X['Pile_altezza_max_m'] = hp.map(lambda v: minmax(v)[1])
X['Fondazioni'] = testo(col('TIPOLOGIA FONDAZIONI')).replace({'Superficiale': 'Superficiali'})
X['Ponte_in_curva'] = sino(col('PONTE IN CURVA'))
X['Orientamento_obliquo'] = sino(col('ORIENTAMENTO OBLIQUO'))
imp = testo(col('MATERIALE IMPALCATO'))
X['Impalcato_testo'] = imp


def impalcato(v):
    if v is None:
        return None
    s = v.lower()
    m = [k for k, pat in (('acciaio', 'acciaio'), ('muratura', r'mur'), ('c.a.p.', r'c\.a\.p'),
                          ('c.a.', r'c\.a\.(?!p)|cls')) if re.search(pat, s)]
    return m[0] if len(m) == 1 else ('misto' if m else None)


X['Impalcato_materiale'] = imp.map(impalcato)
X['Luce_media_campata_m'] = num(col('LUCE MEDIA CAMP'))
X['Luce_totale_m'] = num(col('LUCE TOT'))
X['Lunghezza_complessiva_m'] = num(col('LUNGHEZZA COMPLESSIVA'))
X['Elementi_non_rilevabili'] = testo(col('Elementi non rilevabili'))
X['Reticolo'] = testo(col('TIPOLOGIA RETICOLO')).replace({'secondario/torrente gravina di picciano': 'secondario'})
fa = testo(col('TIPOLOGIA DI ALVEO')).map(lambda v: None if v is None else v.replace('mobille', 'mobile').replace('infase', 'in fase'))
X['Alveo_fondo_testo'] = fa
X['Alveo_fondo'] = fa.map(lambda v: None if v is None else ('fisso/mobile' if 'fisso/mobile' in v else 'fisso' if 'fisso' in v
                                                          else 'mobile' if 'mobile' in v else None))
X['Alveo_evoluzione'] = fa.map(lambda v: None if v is None else ('in fase evolutiva' if 'evol' in v
                                                               else 'in equilibrio' if 'equilibrio' in v else None))
X['Alveo_tipologia'] = testo(col('Tipologia Alveo')).replace({'alveo inglobato in un erreno agricolo': 'alveo inglobato in un terreno agricolo'})
X['Pendenza_tratto_relazione_perc'] = num(col('pendenza media tratto'))
X['Pendenza_tratto_descrizione'] = testo(col('pendenza media tratto')).where(X.Pendenza_tratto_relazione_perc.isna(), None)
cf = testo(col('CONFINAMENTO ALVEO'))
X['Confinamento_testo'] = cf
X['Confinamento'] = cf.map(lambda v: None if v is None else ('semiconfinato' if re.search(r'semi-?confin', v)
                                                           else 'non confinato' if 'non confinato' in v
                                                           else 'confinato' if 'confinato' in v else None))
X['Morfologia_canale'] = cf.map(lambda v: None if v is None else ('intrecciato' if 'intrecciato' in v else 'meandriforme'
                                                                if 'meandri' in v else 'sinuoso' if 'sinuoso' in v
                                                                else 'rettilineo' if re.search('rett?ilineo', v) else None))
X['Arginato'] = sino(col("TIPOLOGIA CORSO D'ACQUA"))
X['A_relazione_database_km2'] = num(col('SUPERFICIE BACINO'))
A_CORR = {58: 58.26, 164: 217.56}
X['A_relazione_km2'] = [A_CORR.get(i, T.A_relazione_km2.get(i)) for i in X.ID]
X['A_relazione_km2'] = X.A_relazione_km2.map(lambda v: None if v is None or pd.isna(v) else float(v))
X['Tratto_sensibile_curvatura'] = sino(col('TRATTO CON SENSIBILE'))
X['Larghezza_alveo_inciso_m'] = num(col('LARGHEZZA ALVEO INCISO'))
X['Larghezza_pile_in_alveo_m'] = num(col('LARGHEZZA PILE IN ALVEO'))
la, lp = X.Larghezza_alveo_inciso_m.astype(float), X.Larghezza_pile_in_alveo_m.astype(float)
X['Restringimento_perc'] = (lp / la * 100).round(2)
X['Ostruzione_su_non_ostruita'] = (lp / (la - lp)).round(4)
X['Cr_perc'] = (X.Ostruzione_su_non_ostruita * 100).round(2)
X['Profondita_piano_posa_m'] = num(col("PROFONDITA' PIANO DI POSA"))
X['Intradosso_fondo_alveo_m'] = num(col('DISTANZA INTRADOSSO'))
X['Quota_P2_m'] = num(col('QUOTA P2'))
X['Quota_P3_m'] = num(col('QUOTA P3'))
X['Angolo_incidenza_non_nullo'] = sino(col('Angolo di incidenza'))
X['Tracce_alluvioni_recenti'] = sino(col('TRACCE O PROVE'))
er = testo(col('PRESENZA DI FENOMENI EROSIVI'))
X['Fenomeni_erosivi'] = er.map(lambda v: None if v is None else ('No' if v.lower() == 'no' else 'Si'))
X['Fenomeni_erosivi_testo'] = er.where(X.Fenomeni_erosivi == 'Si', None)
X['Criticita_difetti'] = testo(col('Criticit'))
for nome, parte in (('Difettosita_strut_fond', 'Difettosità\nSTRUT'), ('CdA_strut_fond', 'CdA\nSTRUT'),
                    ('Difettosita_sismica', 'Difettosità\nSISMICA'), ('CdA_sismica', 'CdA\nSISMICA'),
                    ('CdA_frane', 'CdA\nFrane '), ('CdA_idraulica', 'CdA\nIdraulica'),
                    ('CdA_frane_idraulica', 'CdA\nFrane + idraulica'), ('CdA_finale', 'CdA\nfinale')):
    X[nome] = testo(col(parte)).str.upper()
    X[nome + '_n'] = X[nome].map(CLASSI)
    assert X[nome + '_n'].notna().all(), nome
MORF = [('A_codice_km2', 'Area bacino calcolata'), ('Pendenza_bacino_perc', 'Pendenza media bacino'),
        ('Quota_media_bacino_m', 'Quota media bacino'), ('Rilievo_bacino_m', 'Rilievo bacino'),
        ('Percorso_piu_lungo_km', 'Lunghezza percorso'), ('Perimetro_bacino_km', 'Perimetro bacino'),
        ('Curve_Number_medio', 'Curve Number'), ('Form_factor', 'Form factor'), ('Indice_Melton', 'Indice di Melton'),
        ('Integrale_ipsometrico', 'Integrale ipsometrico'), ('Rapporto_allungamento', 'Rapporto di allungamento'),
        ('Fattore_forma', 'Fattore di forma'), ('Compattezza', 'Compattezza'), ('Circolarita', 'Circolarit'),
        ('Relief_ratio', 'Relief ratio'), ('Rilievo_relativo', 'Rilievo relativo'),
        ('Pendenza_cella_sezione_perc', 'Pendenza cella'), ('Pendenza_tratto_codice_perc', 'Pendenza di tratto centrata'),
        ('Lunghezza_tratto_pendenza_m', 'Lunghezza tratto per'), ('Distanza_aggancio_m', 'Distanza di aggancio')]
for nome, parte in MORF:
    X[nome] = num(col(parte))
X['Lat_sezione'], X['Lon_sezione'] = coord(col('Sezione di calcolo'))
X['Diff_area_km2'] = (X.A_codice_km2.astype(float) - X.A_relazione_km2.astype(float)).round(3)
X['Diff_area_perc'] = (X.Diff_area_km2 / X.A_relazione_km2.astype(float) * 100).round(1)
cl = T.Classe.reindex(X.ID).copy()
for i in A_CORR:
    cl[i] = 'compatibile' if abs(X.Diff_area_perc[i]) <= 15 else cl[i]
X['Classe_compatibilita'] = cl.values
STATO = {58: 'refuso corretto', 164: 'refuso corretto', 98: 'asta verificata (punto 5)', 107: 'asta verificata (punto 5)',
         108: 'asta verificata (punto 5)', 111: 'asta verificata (punto 5)'}
X['Stato_revisione'] = [STATO.get(i, 'buono') for i in X.ID]
X['Note_revisione'] = testo(col('Note revisione'))
X = X.replace({np.nan: None})

# ------------------------------------------------------------------ dizionario
DIZ = {
    'ID': ('identificativo del ponte nel database (originale, 1-212)', '', 'database'),
    'Area_ateneo': ('area assegnata all\'ateneo', '', 'database'),
    'Strada': ('strada (nuova numerazione)', '', 'database'),
    'Strada_google_earth': ('denominazione della strada in Google Earth', '', 'database'),
    'Progressiva_km': ('progressiva come nel database (km+m)', '', 'database'),
    'Progressiva_num_km': ('progressiva in km decimali', 'km', 'da Progressiva_km'),
    'Nome_opera': ('nome dell\'opera', '', 'database'),
    'Lat_inizio': ('latitudine della coordinata iniziale', 'gradi WGS84', 'database'),
    'Lon_inizio': ('longitudine della coordinata iniziale', 'gradi WGS84', 'database'),
    'Lat_fine': ('latitudine della coordinata finale', 'gradi WGS84', 'database'),
    'Lon_fine': ('longitudine della coordinata finale', 'gradi WGS84', 'database'),
    'Epoca_testo': ('epoca di costruzione / ultimo intervento / collaudo come nel database', '', 'database'),
    'Epoca_anno': ('anno (primo anno indicato; "< 1952" diventa 1952)', 'anno', 'da Epoca_testo'),
    'Elaborati_progettuali': ('presenza di elaborati progettuali', '', 'database'),
    'N_campate': ('numero di campate rilevate', '', 'database'),
    'Materiale_spalle': ('materiale delle spalle (refuso "conglomarato" corretto)', '', 'database'),
    'Materiale_pile': ('materiale delle pile (vuoto: ponte senza pile)', '', 'database'),
    'Tipologia_spalle': ('tipologia delle spalle', '', 'database'),
    'Tipologia_pile': ('tipologia delle pile', '', 'database'),
    'Geometria_sezione_pile': ('geometria della sezione delle pile', '', 'database'),
    'Sezione_pile_piena_cava': ('sezione delle pile piena o cava', '', 'database'),
    'Pile_dimensioni_testo': ('dimensioni della sezione delle pile come nel database', '', 'database'),
    'Pile_base_m': ('base della sezione delle pile (pile a fusti: ingombro totale; piu\' sezioni: la prima; un solo '
                    'valore: diametro)', 'm', 'da Pile_dimensioni_testo'),
    'Pile_spessore_m': ('spessore della sezione delle pile (stesse regole)', 'm', 'da Pile_dimensioni_testo'),
    'Pile_altezza_min_m': ('altezza minima delle pile (un solo valore: min = max)', 'm', 'database'),
    'Pile_altezza_max_m': ('altezza massima delle pile', 'm', 'database'),
    'Fondazioni': ('tipologia di fondazioni (vuoto: N.D.)', '', 'database'),
    'Ponte_in_curva': ('ponte in curva', 'Si/No', 'database'),
    'Orientamento_obliquo': ('orientamento obliquo rispetto all\'asse longitudinale', 'Si/No', 'database'),
    'Impalcato_testo': ('materiale impalcato / sistema costruttivo come nel database', '', 'database'),
    'Impalcato_materiale': ('materiale prevalente dell\'impalcato: c.a., c.a.p., muratura, acciaio, misto (piu\' '
                            'materiali)', '', 'da Impalcato_testo'),
    'Luce_media_campata_m': ('luce media della campata', 'm', 'database'),
    'Luce_totale_m': ('luce totale spalla-spalla', 'm', 'database'),
    'Lunghezza_complessiva_m': ('lunghezza complessiva incluse le spalle', 'm', 'database'),
    'Elementi_non_rilevabili': ('elementi non rilevabili', '', 'database'),
    'Reticolo': ('tipologia del reticolo (principale / secondario / artificiale di scolo)', '', 'database'),
    'Alveo_fondo_testo': ('tipologia di alveo come nel database (refusi corretti)', '', 'database'),
    'Alveo_fondo': ('fondo dell\'alveo: mobile, fisso, fisso/mobile', '', 'da Alveo_fondo_testo'),
    'Alveo_evoluzione': ('in equilibrio / in fase evolutiva (vuoto se non indicato)', '', 'da Alveo_fondo_testo'),
    'Alveo_tipologia': ('incassato / alluvionato largo o stretto / inciso', '', 'database'),
    'Pendenza_tratto_relazione_perc': ('pendenza media del tratto indicata nella relazione', '%', 'database'),
    'Pendenza_tratto_descrizione': ('pendenza del tratto quando nel database e\' solo descrittiva', '', 'database'),
    'Confinamento_testo': ('confinamento dell\'alveo come nel database', '', 'database'),
    'Confinamento': ('confinato / semiconfinato / non confinato', '', 'da Confinamento_testo'),
    'Morfologia_canale': ('rettilineo / sinuoso / meandriforme / intrecciato', '', 'da Confinamento_testo'),
    'Arginato': ('corso d\'acqua arginato', 'Si/No', 'database'),
    'A_relazione_database_km2': ('superficie del bacino come scritta nel database (con i refusi)', 'km2', 'database'),
    'A_relazione_km2': ('superficie del bacino della relazione corretta (58: 58.26, 164: 217.56, 21: 13.33, 190: 2.167)',
                        'km2', 'revisione'),
    'Tratto_sensibile_curvatura': ('tratto con sensibile curvatura', 'Si/No', 'database'),
    'Larghezza_alveo_inciso_m': ('larghezza dell\'alveo inciso', 'm', 'database'),
    'Larghezza_pile_in_alveo_m': ('larghezza delle pile in alveo inciso (ID 3 e 4: valori letti da Excel come orari, '
                                  'riportati a 2.45 e 8.20)', 'm', 'database'),
    'Restringimento_perc': ('fattore di restringimento = pile in alveo / alveo inciso x 100', '%', 'calcolato'),
    'Ostruzione_su_non_ostruita': ('area ostruzione / area non ostruita = pile / (alveo - pile)', '', 'calcolato'),
    'Cr_perc': ('Cr = ostruzione / non ostruita x 100', '%', 'calcolato'),
    'Profondita_piano_posa_m': ('profondita\' del piano di posa df', 'm', 'database'),
    'Intradosso_fondo_alveo_m': ('distanza dell\'intradosso dal fondo alveo', 'm', 'database'),
    'Quota_P2_m': ('quota P2 dell\'Autorita\' di Distretto (vuoto: N.D.)', 'm s.l.m.', 'database'),
    'Quota_P3_m': ('quota P3 dell\'Autorita\' di Distretto (vuoto: N.D.)', 'm s.l.m.', 'database'),
    'Angolo_incidenza_non_nullo': ('angolo di incidenza della corrente non nullo', 'Si/No', 'database'),
    'Tracce_alluvioni_recenti': ('tracce o prove di alluvioni recenti (vuoto: "?")', 'Si/No', 'database'),
    'Fenomeni_erosivi': ('presenza di fenomeni erosivi o di scalzamento', 'Si/No', 'da database'),
    'Fenomeni_erosivi_testo': ('descrizione dei fenomeni erosivi', '', 'database'),
    'Criticita_difetti': ('criticita\' dei difetti', '', 'database'),
    'Lat_sezione': ('latitudine della sezione di calcolo del codice', 'gradi WGS84', 'codice'),
    'Lon_sezione': ('longitudine della sezione di calcolo del codice', 'gradi WGS84', 'codice'),
    'Diff_area_km2': ('A_codice_km2 - A_relazione_km2', 'km2', 'calcolato'),
    'Diff_area_perc': ('differenza percentuale rispetto all\'area della relazione', '%', 'calcolato'),
    'Classe_compatibilita': ('compatibile (entro 15%), quasi compatibile (entro 25%, oppure entro 0.1 km2 e 50%), non '
                             'compatibile, senza area relazione', '', 'revisione'),
    'Stato_revisione': ('buono / refuso corretto / asta verificata (punto 5)', '', 'revisione'),
    'Note_revisione': ('note della revisione', '', 'revisione'),
}
for nome, parte in (('Difettosita_strut_fond', 'difettosita\' strutturale e fondazionale'), ('CdA_strut_fond',
                    'classe di attenzione strutturale e fondazionale'), ('Difettosita_sismica', 'difettosita\' sismica'),
                    ('CdA_sismica', 'classe di attenzione sismica'), ('CdA_frane', 'classe di attenzione frane'),
                    ('CdA_idraulica', 'classe di attenzione idraulica'), ('CdA_frane_idraulica',
                    'classe di attenzione frane + idraulica'), ('CdA_finale', 'classe di attenzione finale')):
    DIZ[nome] = (parte, 'BASSA ... ALTA', 'database')
    DIZ[nome + '_n'] = (parte + ' come numero ordinale', '1 Bassa, 2 Medio-Bassa, 3 Media, 4 Medio-Alta, 5 Alta',
                        'da ' + nome)
UNITA = {'A_codice_km2': ('area del bacino calcolata dal codice', 'km2'), 'Pendenza_bacino_perc': ('pendenza media del bacino', '%'),
         'Quota_media_bacino_m': ('quota media del bacino', 'm s.l.m.'), 'Rilievo_bacino_m': ('rilievo del bacino', 'm'),
         'Percorso_piu_lungo_km': ('lunghezza del percorso di flusso piu\' lungo', 'km'),
         'Perimetro_bacino_km': ('perimetro del bacino', 'km'), 'Curve_Number_medio': ('Curve Number medio', ''),
         'Form_factor': ('form factor', ''), 'Indice_Melton': ('indice di Melton', ''),
         'Integrale_ipsometrico': ('integrale ipsometrico', ''), 'Rapporto_allungamento': ('rapporto di allungamento', ''),
         'Fattore_forma': ('fattore di forma', ''), 'Compattezza': ('compattezza', ''), 'Circolarita': ('circolarita\'', ''),
         'Relief_ratio': ('relief ratio', ''), 'Rilievo_relativo': ('rilievo relativo', ''),
         'Pendenza_cella_sezione_perc': ('pendenza della cella della sezione', '%'),
         'Pendenza_tratto_codice_perc': ('pendenza del tratto centrato sul ponte', '%'),
         'Lunghezza_tratto_pendenza_m': ('lunghezza del tratto usato per la pendenza', 'm'),
         'Distanza_aggancio_m': ('distanza di aggancio del punto al reticolo', 'm')}
for k, (d, u) in UNITA.items():
    DIZ[k] = (d, u, 'codice')
assert set(DIZ) == set(X.columns), set(X.columns) ^ set(DIZ)

# ------------------------------------------------------------------ scrittura
wb = Workbook()
ws = wb.active; ws.title = 'Dati'
cols = list(X.columns)
ws.append(cols)
for row in X.itertuples(index=False):
    ws.append([None if v is None else (float(v) if isinstance(v, (np.floating,)) else int(v) if isinstance(v, np.integer)
                                         else v) for v in row])
n = len(X) + 1
LC = get_column_letter(len(cols))
tab = Table(displayName='Livello2', ref=f'A1:{LC}{n}')
tab.tableStyleInfo = TableStyleInfo(name='TableStyleLight9', showRowStripes=True)
ws.add_table(tab)
ws.freeze_panes = 'B2'
for k, c in enumerate(cols, 1):
    lun = max([len(c)] + [len(str(v)) for v in X[c].dropna().head(60)])
    ws.column_dimensions[get_column_letter(k)].width = min(max(9, lun + 2), 40)
POS = {c: get_column_letter(k) for k, c in enumerate(cols, 1)}


def rng(c):
    return f'Dati!${POS[c]}$2:${POS[c]}${n}'


dz = wb.create_sheet('Dizionario')
dz.append(['Colonna', 'Lettera', 'Significato', 'Unita\' / valori', 'Fonte', 'Valori presenti', 'Valori vuoti'])
for c in cols:
    d, u, f = DIZ[c]
    s = X[c].dropna()
    if s.map(lambda v: isinstance(v, str)).any():
        vc = s.value_counts()
        val = '; '.join(f'{k} ({v})' for k, v in vc.head(8).items()) + (' ...' if len(vc) > 8 else '')
        val = val if len(vc) <= 25 else f'{len(vc)} valori diversi'
    else:
        val = f'da {s.min():g} a {s.max():g}' if len(s) else ''
    dz.append([c, POS[c], d, u, f, val, int(X[c].isna().sum())])
for k, w in enumerate([30, 8, 70, 26, 16, 60, 10], 1):
    dz.column_dimensions[get_column_letter(k)].width = w
for r in dz.iter_rows(min_row=2):
    for x in r:
        x.alignment = Alignment(wrap_text=True, vertical='top')
for x in dz[1]:
    x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
dz.freeze_panes = 'A2'

rs = wb.create_sheet('Riepilogo')
B = Font(bold=True)
r = 1
rs.cell(r, 1, f'Database di livello 2: statistiche di partenza ({len(X)} ponti). Le celle sono formule sul foglio Dati: '
              'cambiando i dati si aggiornano.').font = Font(bold=True, size=12)
r += 2
rs.cell(r, 1, 'Ponti per classe di attenzione (numero)').font = B; r += 1
CDA = ['CdA_strut_fond', 'CdA_sismica', 'CdA_frane', 'CdA_idraulica', 'CdA_frane_idraulica', 'CdA_finale',
       'Difettosita_strut_fond', 'Difettosita_sismica']
rs.cell(r, 1, 'Classe').font = B
for k, c in enumerate(CDA, 2):
    rs.cell(r, k, c).font = B
r += 1
r0 = r
for cl in CLASSI:
    rs.cell(r, 1, cl)
    for k, c in enumerate(CDA, 2):
        rs.cell(r, k, f'=COUNTIF({rng(c)},$A{r})')
    r += 1
rs.cell(r, 1, 'totale').font = B
for k in range(2, len(CDA) + 2):
    L_ = get_column_letter(k); rs.cell(r, k, f'=SUM({L_}{r0}:{L_}{r - 1})').font = B
r += 1
rs.cell(r, 1, 'media (1-5)')
for k, c in enumerate(CDA, 2):
    rs.cell(r, k, f'=ROUND(AVERAGE({rng(c + "_n")}),2)')
r += 2


def incrocio(titolo, cr, valori_r, cc, valori_c):
    global r
    rs.cell(r, 1, titolo).font = B; r += 1
    rs.cell(r, 1, f'{cr} \\ {cc}').font = B
    for k, v in enumerate(valori_c, 2):
        rs.cell(r, k, v).font = B
    rs.cell(r, len(valori_c) + 2, 'totale').font = B
    r += 1
    for v in valori_r:
        rs.cell(r, 1, v)
        for k, w in enumerate(valori_c, 2):
            rs.cell(r, k, f'=COUNTIFS({rng(cr)},$A{r},{rng(cc)},{get_column_letter(k)}${r - 1 - valori_r.index(v)})')
        rs.cell(r, len(valori_c) + 2, f'=SUM(B{r}:{get_column_letter(len(valori_c) + 1)}{r})')
        r += 1
    r += 1


COMP = ['compatibile', 'quasi compatibile', 'non compatibile', 'senza area relazione']
incrocio('Classe di compatibilita\' dell\'area per CdA idraulica', 'Classe_compatibilita', COMP, 'CdA_idraulica', list(CLASSI))
incrocio('CdA finale per area dell\'ateneo', 'Area_ateneo', sorted(X.Area_ateneo.dropna().unique()), 'CdA_finale', list(CLASSI))
incrocio('CdA idraulica per tipologia di reticolo', 'Reticolo', sorted(X.Reticolo.dropna().unique()), 'CdA_idraulica', list(CLASSI))
incrocio('CdA strutturale e fondazionale per materiale dell\'impalcato', 'Impalcato_materiale',
         sorted(X.Impalcato_materiale.dropna().unique()), 'CdA_strut_fond', list(CLASSI))
incrocio('Stato della revisione per classe di compatibilita\'', 'Stato_revisione', sorted(X.Stato_revisione.unique()),
         'Classe_compatibilita', COMP)

rs.cell(r, 1, 'Statistiche delle grandezze numeriche').font = B; r += 1
for k, t in enumerate(['Grandezza', 'n', 'media', 'mediana', 'dev. std', 'min', '25%', '75%', 'max'], 1):
    rs.cell(r, k, t).font = B
r += 1
NUM = ['A_relazione_km2', 'A_codice_km2', 'Diff_area_perc', 'Pendenza_bacino_perc', 'Quota_media_bacino_m',
       'Rilievo_bacino_m', 'Percorso_piu_lungo_km', 'Perimetro_bacino_km', 'Curve_Number_medio', 'Form_factor',
       'Indice_Melton', 'Integrale_ipsometrico', 'Rapporto_allungamento', 'Fattore_forma', 'Compattezza', 'Circolarita',
       'Relief_ratio', 'Rilievo_relativo', 'Pendenza_tratto_codice_perc', 'Pendenza_tratto_relazione_perc', 'Epoca_anno',
       'N_campate', 'Luce_media_campata_m', 'Luce_totale_m', 'Lunghezza_complessiva_m', 'Larghezza_alveo_inciso_m',
       'Larghezza_pile_in_alveo_m', 'Restringimento_perc', 'Intradosso_fondo_alveo_m', 'Pile_altezza_max_m']
for c in NUM:
    R_ = rng(c)
    for k, f in enumerate([c, f'=COUNT({R_})', f'=AVERAGE({R_})', f'=MEDIAN({R_})', f'=STDEV({R_})', f'=MIN({R_})',
                           f'=QUARTILE({R_},1)', f'=QUARTILE({R_},3)', f'=MAX({R_})'], 1):
        x = rs.cell(r, k, f)
        if k > 2:
            x.number_format = '0.000'
    r += 1
r += 1
rs.cell(r, 1, 'Correlazione (Pearson) tra classi CdA numeriche e alcune grandezze').font = B; r += 1
VAR = ['A_codice_km2', 'Pendenza_bacino_perc', 'Curve_Number_medio', 'Indice_Melton', 'Restringimento_perc',
       'Intradosso_fondo_alveo_m', 'Epoca_anno', 'Luce_totale_m']
rs.cell(r, 1, 'CdA \\ grandezza').font = B
for k, v in enumerate(VAR, 2):
    rs.cell(r, k, v).font = B
r += 1
for c in ['CdA_idraulica_n', 'CdA_strut_fond_n', 'CdA_sismica_n', 'CdA_frane_n', 'CdA_finale_n']:
    rs.cell(r, 1, c)
    for k, v in enumerate(VAR, 2):
        x = rs.cell(r, k, f'=IFERROR(CORREL({rng(c)},{rng(v)}),"")'); x.number_format = '0.00'
    r += 1
r += 1
rs.cell(r, 1, 'Nota: CORREL usa solo le righe con entrambi i valori; per le classi ordinali e\' un\'indicazione di '
              'massima (meglio una correlazione di rango).').alignment = Alignment(wrap_text=False)
rs.column_dimensions['A'].width = 34
for k in range(2, 12):
    rs.column_dimensions[get_column_letter(k)].width = 16
rs.freeze_panes = 'B1'
vc = wb.create_sheet('Da controllare')
vc.append(['ID', 'Colonna', 'Valore', 'Perche\' controllarlo'])
for i, c, why in [(i, 'Restringimento_perc', 'pile in alveo piu\' larghe dell\'alveo inciso: controllare le due larghezze')
                  for i in X.ID[X.Restringimento_perc.astype(float) > 100]] + \
                 [(i, 'Intradosso_fondo_alveo_m', 'distanza molto grande: forse e\' una quota in m s.l.m.')
                  for i in X.ID[X.Intradosso_fondo_alveo_m.astype(float) > 50]] + \
                 [(i, 'Pile_spessore_m', 'spessore maggiore della base: possibile refuso nel database')
                  for i in X.ID[X.Pile_spessore_m.astype(float) > X.Pile_base_m.astype(float)]] + \
                 [(i, 'Larghezza_pile_in_alveo_m', 'nel database il valore era letto da Excel come orario (2,45 e 8,20)')
                  for i in (3, 4)]:
    vc.append([int(i), c, X.loc[i, c], why])
for k, w in enumerate([8, 28, 12, 80], 1):
    vc.column_dimensions[get_column_letter(k)].width = w
for x in vc[1]:
    x.font = Font(bold=True); x.fill = PatternFill('solid', fgColor='BFBFBF')
wb.move_sheet('Riepilogo', offset=-3)
wb.active = 0
wb.save(out)
print(out, len(X), 'ponti,', len(cols), 'colonne')
