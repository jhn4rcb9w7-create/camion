# Strumenti: come si rifanno i dati dell'app

Gli script che hanno creato i dati di questo sito. Servono solo per aggiornare i dati; l'app non li usa.

Dati di partenza (da scaricare di nuovo):
- Mappa OpenStreetMap dell'Italia `italy-latest.osm.pbf` (download.geofabrik.de), licenza ODbL.
- ANNCSU, Archivio Nazionale dei Numeri Civici e delle Strade Urbane (Agenzia delle Entrate e ISTAT), file `INDIR_ITA_*.csv` e `STRAD_ITA_*.csv`, licenza CC BY 4.0.

Ordine (le cartelle `osm/` e `anncsu/` erano `/home/user/osm` e `/home/user/anncsu`):
1. `osm/extract.py`, `osm/addr.py`, `osm/places.py`: strade, numeri civici e luoghi da OSM (`it.edges.npz`, `it.names.pkl`, `it.addr.pkl`, `places.pkl`).
2. `osm/build2.py`, `osm/export.py`, `osm/export_names.py`: grafo camion e file `cam-*.wasm`, `cam-names.json`.
3. `osm/urban.py`, `osm/fit4.py`, `osm/mket.py`: tempi di guida (`cam-et.wasm`), tarati sui tempi dei navigatori per camion.
4. `osm/build_geom.py`, `osm/mkgeo.py`: forma completa delle strade per la guida (`geo/`).
5. `osm/junctions.py`: uscite e cartelli di direzione (`cam-dest.json`).
6. `osm/mkplaces.py`, `osm/tiles.py`: comuni e frazioni (`italia-luoghi.json`), vie OSM (`vie/`).
7. `anncsu/mkciv.py` poi `anncsu/mkest.py`: tutti i numeri civici per comune (`civ/`). `mkest.py` mette lungo la via, in ordine di numero, i civici che non hanno coordinate, anche quando su OSM la via è scritta in un altro modo (con `EVAL=1` prova le regole sulle vie che hanno le coordinate). Legge anche `STRAD_ITA_*.csv`.
8. `app/mkapp.py`: da `app/ore-guida.html` costruisce `index.html`.

Prove: `app/civtest.js` (ricerca indirizzi, distanza dal punto giusto), `app/dbg.js` (una ricerca), `app/navtest.js` (guida simulata), `anncsu/mkvar.py` e `anncsu/interp_eval.py` (indirizzi scritti male, civici stimati).
Quando cambiano i dati, nell'app cambia il numero di versione (`DATA_V`, `CAM_V`) così i telefoni li riscaricano.
