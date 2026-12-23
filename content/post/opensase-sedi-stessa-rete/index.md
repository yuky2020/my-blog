---
title: "Due uffici con la stessa identica rete"
description: "Milano e Torino usano entrambe 192.168.1.0/24. Invece di rinumerare un ufficio, OpenSASE gli dà un soprannome."
slug: "opensase-sedi-stessa-rete"
date: 2026-12-23T20:11:00+01:00
lastmod: 2026-12-23T20:11:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - NAT
    - Routing
    - Python
keywords:
    - "NETMAP"
    - "reti sovrapposte"
    - "192.168.1.0/24"
    - "site to site"
image: "cover.png"
toc: true
links:
  - title: "ADR-0051 di OpenSASE"
    description: "La mappatura degli indirizzi delle sedi."
    website: https://yuky2020.github.io/opensase/adr/0051-site-address-mapping/
---

## Il problema: tutti abitano al numero 192.168.1

Milano e Torino vanno collegate alla stessa rete aziendale. Il tecnico chiede gli indirizzi. Milano:
`192.168.1.0/24`. Torino: `192.168.1.0/24`.

Non è sfortuna. È il valore di fabbrica di moltissimi router, e nessuno lo cambia finché non serve.

Ora, se qualcuno scrive a `192.168.1.50`, dove va il pacchetto? La rete non può indovinare. Nella prima
versione, infatti, il Control Plane rifiutava la seconda sede: due percorsi uguali non possono convivere.

## La risposta da manuale

La risposta corretta è: cambiate gli indirizzi di una delle due. Vuol dire toccare stampanti, telecamere,
server, il gestionale con un indirizzo scritto dentro da qualcuno che non lavora più lì. In un ufficio
piccolo è un fine settimana. In venti filiali è un progetto.

## Un soprannome per ogni sede

L'alternativa è lasciare in pace gli uffici e cambiare **come li vede il resto della rete**. Milano resta
`192.168.1.x` per chi ci lavora, ma da fuori si chiama `10.201.1.x`. Torino da fuori è `10.201.2.x`.

```mermaid
flowchart LR
    U["ico:portatile Da remoto"] -- "10.201.1.50" --> E["ico:server Edge"]
    U -- "10.201.2.50" --> E
    E --> M["ico:router Milano<br/>10.201.1.x = 192.168.1.x"]
    E --> T["ico:router Torino<br/>10.201.2.x = 192.168.1.x"]
    M --> A["ico:server 192.168.1.50"]
    T --> B["ico:server 192.168.1.50"]
    style E fill:#fde2e4,stroke:#e63946
```

La traduzione avviene sul Connector della sede, l'ultimo punto prima dell'ufficio. L'Edge e i Client non sanno
nulla: vedono indirizzi diversi, come se il problema non fosse mai esistito.

## Non è il NAT di casa

Il router di casa traduce **molti in uno**: tutti escono con lo stesso indirizzo. Da fuori non si può scegliere
con chi parlare.

Qui la traduzione è **uno a uno**. Cambia la prima parte dell'indirizzo, quella della rete. L'ultima resta: il
`.50` di Milano è `.50` anche da fuori. Le due reti devono avere la stessa grandezza, e così ogni indirizzo ha un
solo gemello, in entrambe le direzioni.

In Linux il meccanismo esiste già e si chiama `NETMAP`. Il lavoro vero era un altro.

## Due posti che devono dire la stessa cosa

La mappa è scritta in due posti: nel Control Plane, che distribuisce i percorsi, e nel Connector, che traduce.
Se non coincidono, il traffico per la contabilità di Milano può finire a un indirizzo qualunque.

Perciò, quando un Connector si presenta come attivo per una sede, **dichiara la propria mappa**. Se è diversa
da quella registrata, il Control Plane rifiuta. Meglio una sede scollegata con un errore chiaro che una sede
collegata alla rete sbagliata.

## Che cosa non copre

- **Gli indirizzi scritti dentro i messaggi.** Alcuni protocolli, come la telefonia SIP o il vecchio FTP attivo,
  scrivono il proprio indirizzo nel contenuto. La traduzione cambia la busta, non la lettera: chi legge trova
  `192.168.1.50` e non sa a quale sede appartiene.
- **La confusione umana.** La stessa stampante ha due indirizzi, secondo da dove la si guarda. Il portale li
  mostra entrambi, ma conviene usare i nomi.
- **L'indirizzo di chi arriva.** I computer della sede vedono i colleghi remoti con il loro indirizzo di tunnel.

## Lab

Due sedi uguali e una traduzione in poche righe. Salvate come `sedi.py`:

```python
from ipaddress import ip_address, ip_network


class Sede:
    def __init__(self, nome, vera, mappata):
        self.nome = nome
        self.vera, self.mappata = ip_network(vera), ip_network(mappata)
        if self.vera.prefixlen != self.mappata.prefixlen:
            raise ValueError("le due reti devono avere la stessa dimensione")

    def _sposta(self, ip, da, a):
        """Cambia la rete e conserva la parte dell'host."""
        return a[int(ip_address(ip)) - int(da.network_address)]

    def entra(self, dest):
        return self._sposta(dest, self.mappata, self.vera)

    def esce(self, sorgente):
        return self._sposta(sorgente, self.vera, self.mappata)


sedi = [Sede("Milano", "192.168.1.0/24", "10.201.1.0/24"),
        Sede("Torino", "192.168.1.0/24", "10.201.2.0/24")]

for dest in ("10.201.1.50", "10.201.2.50"):
    sede = next(s for s in sedi if ip_address(dest) in s.mappata)
    vero = sede.entra(dest)
    print(f"{dest} -> {sede.nome}, {vero} | risposta da {sede.esce(vero)}")

ok = all(s.esce(s.entra(ip)) == ip for s in sedi for ip in s.mappata)
print("andata e ritorno per tutti i 512 indirizzi:", ok)

try:
    Sede("Roma", "192.168.0.0/23", "10.201.3.0/24")
except ValueError as e:
    print("Roma:", e)
```

Eseguitelo con `python3 sedi.py`:

```text
10.201.1.50 -> Milano, 192.168.1.50 | risposta da 10.201.1.50
10.201.2.50 -> Torino, 192.168.1.50 | risposta da 10.201.2.50
andata e ritorno per tutti i 512 indirizzi: True
Roma: le due reti devono avere la stessa dimensione
```

Lo stesso `192.168.1.50` compare due volte e non c'è nessuna ambiguità, perché la sede è già stata scelta prima
di tradurre. E l'ultima riga mostra perché le reti devono essere grandi uguali: cinquecento uffici non entrano
in duecentocinquanta porte.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non si poteva aggiungere il nome della sede a ogni pacchetto?</summary>
<p>È l'alternativa valutata e scartata: una tabella di instradamento separata per ogni organizzazione. Avrebbe
richiesto modifiche a ogni percorso dentro l'Edge. E non avrebbe risolto questo caso, perché Milano e Torino
sono della <em>stessa</em> organizzazione.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Certi problemi non si risolvono convincendo tutti a fare la cosa giusta. Si risolvono mettendo un traduttore nel
punto in cui serve, e assicurandosi che traduca con il dizionario di tutti.

La sede ora è collegata, con una sola scatola. Il giorno che la scatola si rompe, l'ufficio è isolato. Il [prossimo capitolo]({{< relref "post/opensase-due-scatole" >}})
ne mette due, e scopre che due possono litigare.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
