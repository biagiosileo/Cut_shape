# Borgo Lumina

RPG 2D in pixel art: dati, regole e strumenti in R/Shiny, gioco in JavaScript/Canvas installabile come PWA e giocabile offline.

## Avvio

```r
install.packages(c("shiny", "jsonlite", "testthat", "png"))  # png serve solo per rigenerare gli sprite
shiny::runApp()                                              # dalla cartella RPG_Project
```

Shiny mostra il gioco, gli editor di creature, mosse e mappe, le simulazioni di bilanciamento e i controlli sui dati. Le modifiche vanno in `data_src/`; **Valida ed esporta** le porta nel gioco, oppure si blocca elencando gli errori.

Per provare la PWA da sola: `Rscript scripts/serve.R`, poi <http://localhost:8080>.

## Comandi

| Azione | Tastiera (rimappabile) | Touch |
|---|---|---|
| Muovi | frecce, WASD | croce |
| Interagisci, conferma | E, Invio, Spazio | A |
| Annulla, corri | X, Esc | B |
| Menu | M | Menu |

## Struttura

- `data_src/` contenuti da modificare: creature, mosse, mappe (una lettera per tile), dialoghi, regole.
- `R/` validazione, regole, simulazioni, esportazione, sprite. `app.R` è l'editor.
- `game/` il gioco statico, da pubblicare così com'è. `game/data/` e `service-worker.js` sono **generati**: non modificarli a mano.
- `tests/` R, JavaScript e prova completa nel browser.

Gli eventi dei dialoghi sono dati: `say`, `set`, `give`, `take`, `heal`, `battle`, `choose_starter`, `step`, `ending`. Gli oggetti di mappa usano `when` con i flag (`"!flag"` = non ancora impostato).

`build.R` crea anche `dist/borgo-lumina.html`: tutto il gioco in un solo file, comodo da inviare o aprire su un computer. Non è una PWA: per l'offline su iPhone serve la cartella `game/` pubblicata.

## Regole

- PS = `floor(2 * base * L / 100) + 2L + 15`; altre statistiche = `floor(2 * base * L / 100) + 5`.
- Danno: formula della guida × STAB 1,25 × tipo (1,2 o 0,9) × casuale 0,6–1 × critico 1,5 (12,5%).
- Con i moltiplicatori di tipo iniziali (1,5 e 0,6) il tipo decideva quasi il 100% degli scontri. Ora il tipo favorevole vince circa l'80–95% a parità di livello.

Il motore esiste in R (`R/battle.R`) e in JavaScript (`game/js/battle.js`). R genera combattimenti di riferimento e i test verificano che JavaScript li riproduca turno per turno: cambiando una regola vanno aggiornati entrambi.

## Prima di ogni pubblicazione

```sh
Rscript scripts/build.R       # valida, esporta, aggiorna la versione della cache
Rscript tests/testthat.R
npm test                      # Node 20 o successivo, nessuna dipendenza
npm run e2e                   # facoltativo, richiede Playwright
```

## Sul telefono, offline

1. Pubblicare `game/` su un hosting HTTPS. Il workflow `.github/workflows/pages.yml` lo fa su GitHub Pages a ogni modifica su `main`, dopo aver scelto Settings > Pages > Source: GitHub Actions. Il sito è pubblico.
2. Aprire l'indirizzo sul telefono. iPhone: Safari, Condividi, Aggiungi alla schermata Home. Android: Chrome, menu, Installa app.
3. Aprire il gioco **dall'icona** una volta con la rete e attendere "Pronto: ora puoi giocare anche offline". Su iPhone l'app installata può avere una memoria separata da Safari.
4. Provare in modalità aereo.

## Da fare

Prova su iPhone e Android reali, musica, convertitore da Tiled, `renv`. WebR non serve: le regole girano già in JavaScript.

Font: Jersey 15, licenza OFL in `game/assets/fonts/LICENSE.txt`. Grafica originale generata da `R/sprites.R`.
