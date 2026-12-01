# Test automatici

Un Chrome automatico apre l'app e il programma archivio e fa quello che farebbe un tecnico, con **dati finti** (nessun cliente vero, nessun accesso a Google Drive, al CRM o a Outlook: tutte le chiamate verso internet sono bloccate).

## Cosa controllano
| File | Cosa prova |
|---|---|
| `test_app.py` | home con tutte le schede; ogni scheda si apre; contratto finto dal CRM (`#crm=`) che compila l'Installazione (dispositivo, monitor, back office); note del rapportino; PDF; Mail al magazzino senza destinatari fissi; archivia e ritrova un lavoro; «Condividi» non c'è più; numeri di versione allineati |
| `test_archivio_pc.py` | programma archivio su PC e «Archivio squadra» sul telefono; app in modalità modifica (`?edit=1`) usata dal programma |
| `test_impaginazione.py` | nessuna pagina più larga dello schermo a 360, 390, 820 e 1366 px; foto delle pagine in `test-results/` |

In ogni test, un errore JavaScript o in console fa fallire la prova.

## Dove girano
- **Su GitHub**, da soli, a ogni caricamento (scheda **Actions** del repository). Se qualcosa non va compare una ✗ rossa e arriva una mail. Il sito si aggiorna comunque: è solo un avviso. Le schermate si scaricano dall'esecuzione, voce «schermate».
- **In chat con Claude**, prima di ogni build.

## Lanciarli a mano (PC con Python)
```
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m pytest tests -v
```

## Aggiungere un test
Ogni volta che si corregge un errore, si aggiunge un test che lo avrebbe trovato: così non torna. I contratti finti stanno in `dati.py`.
