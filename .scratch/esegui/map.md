# Pulsante "Esegui" e revisione

Status: pubblicati il 24 dicembre 2026

- Per accendere il pulsante in un articolo: `esegui: true` nel front matter. Vale per i blocchi `python` che usano solo la libreria standard e non leggono da tastiera.
- `assets/js/esegui.js` (interfaccia), `assets/js/python-worker.js` (Python in un worker), Pyodide 314.0.8 in `static/lib`, caricato solo al clic.
- Rivisti i 12 articoli di "Da dove comincio?". Serie iPod: i Classic hanno un DAC Cirrus Logic, A1137 è un Nano, i Classic di 6ª e 6.5ª generazione vedono circa 128 GB con il firmware Apple.
- Da verificare: i connettori dei dischi in `da-hdd-a-storage-flash`.

## Secondo giro (24 dicembre 2026)

- "Esegui" su tutti e dieci i capitoli di "Cosa succede quando". Il codice si estrae con `textContent`: `innerText` raddoppia le righe evidenziate.
- Riviste per intero le serie iPod, Linux hardening e Sicurezza cloud. Controllati tutti i link esterni degli articoli precedenti al 20 dicembre.
- Nei file di configurazione i commenti vanno su righe proprie: systemd, auditd, redis.conf, journald e dnf non li accettano a fine riga.
- Riviste per intero anche Crittografia, Zero Trust, DevSecOps e Network Security. Le regole nftables complete si validano con `unshare -rn nft -c -f file`; i limiti sugli echo ICMP vanno prima di `ct state established`.
- Su questo PC Cloudflare Gateway ispeziona il TLS: i certificati visti con `openssl s_client` non sono quelli veri del sito.
