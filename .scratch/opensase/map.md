# Serie "Dentro OpenSASE" — mappa

Status: in corso
Richiesta dell'utente (2026-12-23): una serie dedicata a OpenSASE, con articoli "interessanti al massimo".

## Taglio

- Italiano. Storie di ingegneria (problema, alternative, bug, codice), non documentazione tradotta.
- Autore = autore del progetto: dirlo, e dire sempre che cosa la soluzione non copre.
- Fatti solo da `origin/main` di yuky2020/opensase: ADR, codice, changelog, rapporti. Niente esperienze
  personali o numeri inventati.
- Non nominare prodotti concorrenti.
- Lab eseguito davvero, piccolo, senza bisogno di installare OpenSASE.
- Dire che la revisione esterna della parte post-quantum manca, finché la issue #117 è aperta.
- Front matter: title e description sempre tra virgolette doppie. Prima del push: `hugo --minify --gc`.
- Cover: `scripts/make-cover.py` con kicker "OpenSASE · NN".
- A ogni capitolo: spostarlo in "Già online" nella pagina `opensase-la-serie` e linkarlo dal precedente.
- Serie autonoma: non fa parte del pool dell'agente cloud Network Security.

## Capitoli e fonti

- [x] 00 opensase-la-serie
- [x] 01 opensase-wireguard-post-quantum: ADR-0002, `pkg/pqsession`
- [x] 02 opensase-certificato-rubato: sectest-2026-11-20 (ST-01, ST-02, ST-10)
- [x] 03 opensase-wireguard-tls-443: ADR-0056, `internal/wgtls`, `mobile/fallback.go`
- [x] 04 opensase-kill-switch: ADR-0032, ADR-0054, codice nftables e WFP
- [x] 05 opensase-connector-ztna: ADR-0013, ADR-0049
- [x] 06 opensase-confini-tenant: ADR-0063, ADR-0031 (guardia OIDC), ADR-0016
- [ ] 07 SNI ed ECH: ADR-0017, ADR-0030
- [ ] 08 DLP nei PDF: ADR-0021, ADR-0026, ADR-0029
- [ ] 09 Browser isolato: ADR-0057, ADR-0059
- [ ] 10 Audit concatenato: ADR-0028
- [ ] 11 Storie di release: CHANGELOG 1.0.1, ADR-0038
