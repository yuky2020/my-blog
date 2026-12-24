# Rifiniture del sito

Status: pronte sul branch `rifiniture`, da pubblicare

- `data/percorsi.yaml`: i tre ingressi di "Da dove comincio?" in home.
- `scripts/make-cover.py`: copertine al neon, stessi parametri di prima. `scripts/rifai-copertine.py` le rifà in blocco.
- Mermaid 11.12.2 e KaTeX 0.16.9 sono in `static/lib`, presi da npm con impronta verificata. Per aggiornarli: nuova cartella con la versione nel nome, poi `assets/js/diagrammi.js` e `layouts/partials/katex.html`.
