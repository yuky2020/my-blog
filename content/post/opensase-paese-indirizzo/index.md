---
title: "In che paese sta un indirizzo IP?"
description: "Bloccare il traffico per paese sembra una regola semplice. Dietro c'è una tabella di intervalli piena di buchi, e un \"non lo so\" che apre o chiude a seconda della frase."
slug: "opensase-paese-indirizzo"
date: 2026-12-23T20:06:00+01:00
lastmod: 2026-12-23T20:06:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - GeoIP
    - Firewall
    - Python
keywords:
    - "GeoIP"
    - "blocco per paese"
    - "ASN"
    - "ricerca binaria"
image: "cover.png"
toc: true
links:
  - title: "ADR-0044 di OpenSASE"
    description: "Regole per paese e ASN."
    website: https://yuky2020.github.io/opensase/adr/0044-geo-asn-criteria/
---

## Il problema: un numero non ha una bandiera

"Blocca il traffico verso il paese X" è una delle richieste più comuni per un firewall. Il firewall però vede
un indirizzo come `203.0.113.99`, e un indirizzo non contiene nessun paese.

Il legame va cercato in una tabella esterna. Gli indirizzi sono assegnati a blocchi, e qualcuno raccoglie
quali blocchi usa quale paese. OpenSASE adopera i file liberi di DB-IP, aggiornati ogni mese.

## Una tabella di intervalli

La tabella non elenca indirizzi, ma **intervalli**: da questo a quello, Italia. Sono circa 30 MB di testo, e
su ogni nuova connessione bisogna trovare la riga giusta in un tempo che nessuno noti.

Il trucco è trattare gli indirizzi come numeri e ordinare le righe. Poi si cerca a metà, e a metà della metà.
Nelle misure fatte sul progetto, con i file di dicembre 2026, una ricerca richiede circa **80 nanosecondi**.

C'è un dettaglio che sembra pignoleria. Tra un intervallo e l'altro ci sono **buchi**: indirizzi che nessuna
riga copre. Quando si trova la riga più vicina bisogna ancora controllare di esserci dentro, altrimenti ogni
buco eredita il paese del vicino.

## Chi valuta la regola

```mermaid
flowchart LR
    F[("ico:globo Tabella pubblica")] -- "ogni settimana" --> C["ico:server Control Plane"]
    C -- "solo i paesi citati<br/>nelle regole" --> E["ico:router Edge<br/>decide"]
    D["ico:telefono Dispositivo"] -- "non decide, chiede" --> E
    style E fill:#fde2e4,stroke:#e63946
```

Come per le [categorie]({{< relref "post/opensase-categorie-otto-byte" >}}), il dispositivo non riceve la
tabella. Decide l'Edge, che a sua volta scarica solo gli intervalli dei paesi nominati in qualche regola. Se
nessuno parla del Giappone, le righe del Giappone non viaggiano.

## "Non lo so" è una risposta

Che cosa succede con un indirizzo che non è in tabella, o quando la tabella non è ancora arrivata?

La condizione **non corrisponde**. Sembra ovvio, ma l'effetto dipende da come è scritta la regola:

- *"blocca il paese X"*: l'indirizzo ignoto **passa**;
- *"consenti solo i paesi A e B, blocca il resto"*: l'indirizzo ignoto è **bloccato**.

La stessa risposta, "non lo so", apre in un caso e chiude nell'altro. Chi vuole un controllo rigoroso deve
scrivere la seconda. Per questo il portale mostra anche da quanto tempo la tabella è stata caricata.

## Oltre il paese: chi possiede la rete

Accanto al paese si può usare il numero di **sistema autonomo**, cioè l'organizzazione che gestisce quel
pezzo di Internet. Spesso è la domanda migliore: "tutto il traffico verso questo fornitore di hosting" è un
criterio più preciso di "tutto il traffico verso questo paese".

## Che cosa non copre

- **La verità geografica.** Un servizio distribuito risponde da decine di città con lo stesso indirizzo. La
  tabella gli assegna un paese solo, spesso quello della sede legale.
- **Chi vuole nascondersi.** Affittare un server in un altro paese costa pochi euro. Il blocco per paese
  riduce il rumore, non ferma un attaccante deciso.
- **Il paese di chi si collega.** La regola guarda la destinazione del traffico, non dove si trova l'utente.

È un filtro grossolano e va trattato così: utile come primo strato, pessimo come unico.

## Lab

Una tabella con quattro righe, su indirizzi riservati alla documentazione. I paesi sono inventati. Salvate
come `paesi.py`:

```python
from bisect import bisect_left
from ipaddress import ip_address

# (inizio, fine, paese): indirizzi riservati alla documentazione
TABELLA = [
    ("192.0.2.0", "192.0.2.127", "IT"),
    ("192.0.2.128", "192.0.2.255", "FR"),
    ("198.51.100.0", "198.51.100.255", "DE"),
    ("203.0.113.0", "203.0.113.99", "JP"),
]
righe = sorted((int(ip_address(b)), int(ip_address(a)), p) for a, b, p in TABELLA)
fini = [r[0] for r in righe]


def paese(ip):
    """La prima riga la cui fine non è prima di ip. Poi si guarda l'inizio."""
    x = int(ip_address(ip))
    i = bisect_left(fini, x)
    if i < len(righe) and righe[i][1] <= x:
        return righe[i][2]
    return None


def decide(ip, regole, predefinita="consenti"):
    for paesi, azione in regole:
        if paese(ip) in paesi:
            return azione
    return predefinita


blocca_jp = [({"JP"}, "blocca")]
solo_europa = [({"IT", "FR", "DE"}, "consenti")]

print("indirizzo        paese  'blocca JP'  'solo IT, FR, DE'")
for ip in ("192.0.2.127", "192.0.2.128", "203.0.113.99", "203.0.113.100"):
    print(f"{ip:16} {paese(ip) or '?':6} {decide(ip, blocca_jp):12} "
          f"{decide(ip, solo_europa, 'blocca')}")
```

Eseguitelo con `python3 paesi.py`:

```text
indirizzo        paese  'blocca JP'  'solo IT, FR, DE'
192.0.2.127      IT     consenti     consenti
192.0.2.128      FR     consenti     consenti
203.0.113.99     JP     blocca       blocca
203.0.113.100    ?      consenti     blocca
```

L'ultima riga è quella che conta. L'indirizzo `203.0.113.100` sta un passo oltre la fine dell'intervallo, e il
paese è sconosciuto. La prima regola lo lascia passare, la seconda lo ferma. Nessuna delle due ha un bug:
rispondono a domande diverse.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché cercare la fine dell'intervallo e non l'inizio?</summary>
<p>Vanno bene entrambi, purché poi si controlli l'altro estremo. Cercando la prima fine non minore dell'indirizzo,
resta un solo confronto da fare: l'inizio viene prima? Se sì, l'indirizzo è dentro. Se no, siamo in un buco.
Dimenticare quel confronto è il bug classico di queste tabelle.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Una regola sul paese sembra un fatto, ed è una stima presa da una tabella di altri. Funziona bene se chi la
scrive sa da dove viene la risposta, e che cosa succede quando la risposta manca.

Fin qui abbiamo deciso che cosa può uscire. Il [prossimo capitolo]({{< relref "post/opensase-stampante-tunnel" >}}) parla di ciò che *non* deve entrare nel tunnel: la
stampante a due metri dalla scrivania.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
