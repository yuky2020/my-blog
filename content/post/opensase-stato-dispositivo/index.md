---
title: "Il portatile che risponde \"non lo so\""
description: "Controllare lo stato di un dispositivo vuol dire gestire tre risposte, non due. E ricordare che per un computer 9 può essere più grande di 10."
slug: "opensase-stato-dispositivo"
date: 2026-12-23T20:15:00+01:00
lastmod: 2026-12-23T20:15:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Zero Trust
    - Endpoint
    - Python
keywords:
    - "device posture"
    - "zero trust"
    - "confronto versioni"
    - "conformità dispositivi"
image: "cover.png"
toc: true
links:
  - title: "ADR-0035 di OpenSASE"
    description: "Lo stato dei dispositivi."
    website: https://yuky2020.github.io/opensase/adr/0035-device-posture/
---

## Il problema: identità giusta, computer sbagliato

La persona è quella vera, il certificato è valido. Il portatile però ha un sistema operativo di quattro anni
fa, il disco in chiaro e nessun blocco schermo. Lasciato su un treno, consegna tutto a chi lo trova.

Sapere *chi* si collega non basta. Serve sapere anche **in che condizioni**. In inglese si chiama *device
posture*.

## Che cosa si chiede

Il Client raccoglie pochi segnali: versione del sistema e del programma, disco cifrato, blocco schermo,
firewall su Windows, dispositivo gestito dall'azienda. Li manda al collegamento e poi ogni quindici minuti, o
subito se cambia qualcosa.

Solo dati che il sistema offre senza permessi speciali. Niente elenco delle app installate, niente file.

## Tre risposte, non due

"Il disco è cifrato?" sembra una domanda da sì o no. In pratica le risposte sono tre: sì, no e **non lo so**.
Alcuni sistemi non espongono l'informazione, altri la negano.

Trattare "non lo so" come "no" punisce chi non ha colpe. Trattarlo come "sì" regala un modo per passare: basta
non rispondere. OpenSASE tiene i tre casi separati nel rapporto, e poi applica una regola netta: **se il
requisito è obbligatorio, "non lo so" non basta**.

Vale anche per il silenzio completo. Un dispositivo che non ha mai mandato un rapporto fallisce tutti i
controlli. Con un'eccezione pratica: nei primi dieci minuti dopo l'iscrizione non scatta nulla, perché il primo
rapporto deve avere il tempo di arrivare.

## Nove è più grande di dieci

La versione minima nasconde una trappola classica. Le versioni sono testo, e nel testo `"10.0"` viene **prima**
di `"9.0"`, perché 1 viene prima di 9. Un controllo scritto in fretta blocca chi è aggiornato e fa entrare chi
non lo è.

Vanno confrontate numero per numero, trattando i pezzi mancanti come zero: `14` e `14.0.0` sono uguali.

## Limitare, non espellere

Che cosa fare di chi fallisce? Chiudergli tutto sembra rigoroso, ma ha un difetto: per aggiornare il sistema
serve la rete.

```mermaid
flowchart LR
    D["ico:portatile Dispositivo"] -- "rapporto" --> C{"Control Plane"}
    C -- "in regola" --> OK["ico:ok Regole normali"]
    C -- "fallisce" --> R["ico:scudo Regole ristrette<br/>solo per rimediare"]
    R -- "aggiorna e riprova" --> D
    style R fill:#fde2e4,stroke:#e63946
```

Il dispositivo riceve un documento **ristretto**: niente app interne, tutto bloccato, tranne il DNS, il Control
Plane e i siti che servono a rimediare. L'app mostra che cosa non va e come sistemarlo. Appena il rapporto torna
in regola, arrivano le regole normali.

Il bello è che non è servito un nuovo punto di controllo. Client ed Edge applicano già il documento firmato.
Qui cambia solo il contenuto.

## Che cosa non copre

- **Chi mente.** È il limite più importante. Il rapporto arriva su un canale autenticato, quindi viene da quel dispositivo, ma lo
  scrive un programma che gira *su quel dispositivo*. Chi lo controlla può dichiarare ciò che vuole.
- **La prova vera.** Servirebbe un chip che garantisce lo stato del sistema. È previsto più avanti, non c'è oggi.
- **Un sistema aggiornato ma infetto.** Questi segnali misurano le buone abitudini, non le infezioni.

La posture alza il livello di chi è in buona fede. Non ferma chi non lo è, e il modello delle minacce del
progetto lo dice.

## Lab

Quattro dispositivi e un confronto di versioni. Salvate come `stato.py`:

```python
def versione(v):
    parti = [int(p) if p.isdigit() else 0 for p in v.removeprefix("v").split(".")]
    return parti + [0] * (4 - len(parti))


print("'10.0' < '9.0' come testo:  ", "10.0" < "9.0")
print("'10.0' < '9.0' come numeri: ", versione("10.0") < versione("9.0"))
print("'14' uguale a '14.0.0':     ", versione("14") == versione("14.0.0"))

RICHIESTI = ["disco cifrato", "blocco schermo"]
MINIMA = "14"


def falliti(rapporto):
    if rapporto is None:  # mai ricevuto niente
        return ["versione"] + RICHIESTI
    esito = []
    if versione(rapporto["versione"]) < versione(MINIMA):
        esito.append("versione")
    # None vuol dire "non lo so", e non basta
    return esito + [c for c in RICHIESTI if rapporto.get(c) is not True]


DISPOSITIVI = {
    "Anna": {"versione": "15", "disco cifrato": True, "blocco schermo": True},
    "Bruno": {"versione": "9.0", "disco cifrato": True, "blocco schermo": True},
    "Carla": {"versione": "14.0", "disco cifrato": None, "blocco schermo": True},
    "Dario": None,
}
for nome, r in DISPOSITIVI.items():
    f = falliti(r)
    print(f"{nome:6} {'in regola' if not f else 'limitato: ' + ', '.join(f)}")
```

Eseguitelo con `python3 stato.py`:

```text
'10.0' < '9.0' come testo:   True
'10.0' < '9.0' come numeri:  False
'14' uguale a '14.0.0':      True
Anna   in regola
Bruno  limitato: versione
Carla  limitato: disco cifrato
Dario  limitato: versione, disco cifrato, blocco schermo
```

Bruno ha la versione 9 e viene fermato, ma con il confronto tra testi `"9.0"` sarebbe risultata più recente di
`"14"`. Carla ha tutto a posto tranne un "non lo so", e il sistema glielo dice per nome. È la differenza tra un
divieto e un'indicazione.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Se si può mentire, a che serve?</summary>
<p>A quasi tutto il resto. La maggior parte dei portatili rischiosi non appartiene a un attaccante, ma a qualcuno che
ha rimandato l'aggiornamento per mesi. Per loro un avviso chiaro e un accesso ridotto funzionano. L'errore
sarebbe presentare questo controllo come una garanzia.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un controllo utile non deve essere infallibile. Deve dire con precisione che cosa sa, che cosa non sa, e
lasciare aperta la strada per rimettersi in regola.

Il dispositivo è a posto. Ma davanti alla tastiera c'è ancora la persona giusta? Nel [prossimo capitolo]({{< relref "post/opensase-accedi-di-nuovo" >}}) un'app importante lo
chiede di nuovo.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
