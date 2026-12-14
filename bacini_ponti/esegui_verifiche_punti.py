"""
Verifiche con la procedura del manuale su piu' punti (un punto per asta sotto il ponte): lancia verifica_manuale_punto.py
per ogni punto, raddoppiando il buffer se il bacino tocca il bordo del ritaglio (passo A6).
Uso: python3 esegui_verifiche_punti.py <punti.csv: ID,sigla,X,Y,soglia,buffer,descrizione> <dem> <cn> <cartella uscita>
"""
import csv, json, os, shutil, subprocess, sys

punti, dem, cn, out = sys.argv[1:5]
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verifica_manuale_punto.py')
env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
for r in csv.DictReader(open(punti)):
    buf = float(r['buffer'])
    while True:
        d = os.path.join(out, f"ID{r['ID']}", 'qgis', f"punto_{r['sigla']}")
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        print(f"ID {r['ID']} punto {r['sigla']} ({r['descrizione']}): buffer {buf:.0f} m", flush=True)
        res = subprocess.run(['/usr/bin/python3.12', '-I', script, r['ID'], r['sigla'], r['X'], r['Y'], r['soglia'],
                              dem, cn, str(buf), d], env=env, capture_output=True, text=True, cwd='/tmp')
        f = os.path.join(d, f"p{r['ID']}{r['sigla']}_misure.json")
        if not os.path.exists(f):
            print('  ERRORE', res.stderr[-1500:], flush=True); break
        m = json.load(open(f))
        print(f"  A {m['A']} km2, tocca il bordo: {m['tocca_bordo']}", flush=True)
        if m['tocca_bordo'] == 'no' or buf >= 48000:
            break
        buf *= 2
