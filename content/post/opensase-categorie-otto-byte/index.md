---
title: "Sei milioni di siti, otto byte ciascuno"
description: "Bloccare una categoria di siti vuol dire consultare un elenco enorme a ogni connessione. Come farlo stare in poca memoria buttando via i nomi."
slug: "opensase-categorie-otto-byte"
date: 2026-12-23T20:03:00+01:00
lastmod: 2026-12-23T20:03:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - DNS
    - Strutture dati
    - Python
keywords:
    - "categorie web"
    - "FNV-1a"
    - "ricerca binaria"
    - "filtro DNS"
image: "cover.png"
toc: true
links:
  - title: "ADR-0022 di OpenSASE"
    description: "Categorie web da un elenco pubblico."
    website: https://yuky2020.github.io/opensase/adr/0022-web-categories-ut1/
---

## Il problema: un elenco più grande del resto

"Blocca il gioco d'azzardo" è una richiesta ragionevole. Tradurla in domini, a mano, è impossibile.

Esistono elenchi pubblici. OpenSASE usa quello dell'Università di Tolosa, mantenuto da oltre vent'anni per le
scuole francesi. Quando l'ho integrato conteneva 69 categorie e **5,8 milioni di domini**. Una sola, quella
per adulti, ne ha 4,6 milioni.

Le regole normali viaggiano dentro il documento firmato che arriva a ogni dispositivo. Qui non si può: ogni
telefono scaricherebbe decine di megabyte per consultarne una riga.

## Primo taglio: chi ne ha bisogno?

Il telefono, in realtà, non ne ha bisogno. Le sue richieste DNS e le sue connessioni passano già dall'Edge.
Basta che l'elenco stia lì, e nelle regole del dispositivo viaggia solo il **nome** della categoria: pochi
byte.

Anche l'Edge può essere pigro. Ogni trenta secondi guarda quali categorie usano i dispositivi collegati, e
chiede solo quelle.

```mermaid
flowchart LR
    L[("ico:documento Elenco pubblico<br/>5,8 milioni di nomi")] -- "una volta al giorno" --> C["ico:server Control Plane<br/>tutto l'elenco"]
    C -- "solo le categorie in uso" --> E["ico:router Edge"]
    C -- "solo i nomi delle categorie" --> D["ico:telefono Dispositivo"]
    style E fill:#fde2e4,stroke:#e63946
```

## Secondo taglio: servono davvero i nomi?

L'Edge deve rispondere a una domanda sola: *questo nome è nell'elenco?* Per rispondere non serve conservare i
nomi. Basta un'impronta.

Ogni dominio diventa un numero di 64 bit, cioè **8 byte**, qualunque sia la sua lunghezza. I numeri si
ordinano e si mettono in fila, senza puntatori né spazi. Per cercare si apre a metà, come un dizionario:
anche con milioni di voci bastano poco più di venti confronti.

Il risultato è circa 37 MB per la categoria più grande, invece delle centinaia di una struttura normale.

## E se due nomi hanno la stessa impronta?

Può succedere: un sito innocente potrebbe avere, per caso, lo stesso numero di uno bloccato. Quanto è
probabile?

I numeri possibili sono 2⁶⁴, quelli occupati meno di sei milioni. Per un nome qualunque la probabilità è
circa **una su tremila miliardi**. È molto più facile che l'elenco stesso contenga un errore, e per quelli c'è
comunque la lista delle eccezioni.

La funzione usata, FNV-1a, non è crittografica. Va bene così: non deve resistere a un avversario, deve solo
spargere bene i nomi. Chi costruisse un dominio con la stessa impronta di uno bloccato otterrebbe solo di
farsi bloccare.

## I sottodomini

Se `scommesse.example` è nell'elenco, va fermato anche `www.live.scommesse.example`. Le impronte però non
hanno parentela: cambiando una lettera cambia tutto.

La soluzione è cercare più volte, togliendo un'etichetta da sinistra a ogni giro. Sono tre o quattro ricerche
invece di una, e non se ne accorge nessuno.

## Che cosa succede quando l'elenco manca

Un Edge appena avviato può non avere ancora l'elenco. Bloccare tutto nell'attesa fermerebbe l'azienda intera
per un filtro che è, per natura, approssimativo. Quindi qui si **lascia passare**, si scrive l'errore nel
registro e si riprova.

È la scelta opposta a quella dell'[ispezione TLS]({{< relref "post/opensase-chiave-ispezione" >}}), dove si
chiude. Non esiste una risposta giusta per ogni controllo. Dipende da che cosa costa di più: il traffico
fermo o quello non controllato.

## Il bug della linea lenta

Dopo la 1.2.0 è venuto fuori un difetto. Il collegamento con il Control Plane aveva un tempo massimo di 15
secondi, sensato per messaggi piccoli. Su una linea lenta, l'elenco non faceva in tempo ad arrivare.

L'Edge riprovava, e veniva interrotto di nuovo. Siccome senza elenco si lascia passare, il filtro
semplicemente **non funzionava**. La correzione, che uscirà nella prossima versione, concede dieci minuti a
questi scaricamenti.

Un limite di tempo va scelto in base a ciò che si trasporta. E un controllo che, in caso di guasto, lascia
passare ha bisogno di qualcuno che legga gli errori.

## Che cosa non copre

- **I siti nuovi.** Un elenco conosce ieri. Per questo c'è una categoria a parte per i domini appena
  registrati.
- **Gli errori dell'elenco.** Falsi positivi e buchi sono quelli della fonte. Si correggono con le eccezioni.
- **Un indirizzo dentro un sito misto.** Senza ispezione si blocca un dominio intero, non una sua pagina.

## Lab

Confrontiamo le due strutture su trecentomila nomi inventati. Salvate come `elenco.py`:

```python
import sys
import time
from array import array
from bisect import bisect_left

N = 300_000


def fnv1a(nome):
    """FNV-1a a 64 bit: xor con il byte, poi moltiplica."""
    h = 0xCBF29CE484222325
    for b in nome.encode():
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


nomi = [f"sito-numero-{i}.example" for i in range(N)] + ["scommesse.example"]
insieme = set(nomi)
elenco = array("Q", sorted(fnv1a(n) for n in nomi))

peso_set = sys.getsizeof(insieme) + sum(sys.getsizeof(n) for n in insieme)
print(f"nomi in un set:     {peso_set / len(nomi):6.1f} byte per nome")
print(f"impronte ordinate:  {elenco.itemsize:6.1f} byte per nome")


def presente(h):
    i = bisect_left(elenco, h)
    return i < len(elenco) and elenco[i] == h


def cerca(host):
    """Prova il nome intero, poi toglie un'etichetta alla volta."""
    host = host.lower().rstrip(".")
    while "." in host:
        if presente(fnv1a(host)):
            return host
        host = host.split(".", 1)[1]
    return None


for host in ("www.live.Scommesse.example.", "scommesse.example.org", "nonscommesse.example"):
    print(f"{host:29} -> {cerca(host)}")

n = 5_800_000
print(f"falso allarme, {n:,} nomi: circa 1 su {2**64 / n:.0e}")
```

Eseguitelo con `python3 elenco.py`:

```text
nomi in un set:       94.6 byte per nome
impronte ordinate:     8.0 byte per nome
www.live.Scommesse.example.   -> scommesse.example
scommesse.example.org         -> None
nonscommesse.example          -> None
falso allarme, 5,800,000 nomi: circa 1 su 3e+12
```

Notate gli ultimi due casi. `scommesse.example.org` contiene il nome bloccato ma appartiene a qualcun altro.
`nonscommesse.example` finisce con le stesse lettere, ma è un altro dominio. Lavorare per etichette, e non per
lettere, evita entrambi gli errori.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non un filtro di Bloom, che occupa ancora meno?</summary>
<p>Con uno o due byte per nome il filtro di Bloom sbaglierebbe molto più spesso: una volta su cento o su mille,
non una su tremila miliardi. Su milioni di richieste al giorno vorrebbe dire bloccare siti a caso, senza poter
spiegare perché. Qui otto byte sono già abbastanza pochi, e la ricerca resta facile da capire.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Prima di ottimizzare una struttura conviene chiedersi che domanda le verrà fatta. Se la risposta è solo sì o
no, i dati originali spesso non servono più.

Un nome sospetto si riconosce da un elenco. Un file sospetto va aperto. Nel [prossimo capitolo]({{< relref "post/opensase-antivirus-busta" >}}) l'antivirus risponde
"pulito" davanti a un file che conosce benissimo.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
