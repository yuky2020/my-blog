---
title: "Due portatili nella stessa stanza"
description: "Farli parlare senza passare da un server lontano vuol dire aprire due varchi nello stesso momento. E decidere chi controlla, quando l'Edge non vede più niente."
slug: "opensase-collegamento-diretto"
date: 2026-12-23T20:09:00+01:00
lastmod: 2026-12-23T20:09:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Mesh
    - NAT
    - Python
keywords:
    - "hole punching"
    - "NAT traversal"
    - "rete mesh"
    - "WireGuard"
image: "cover.png"
toc: true
links:
  - title: "ADR-0034 di OpenSASE"
    description: "La rete tra dispositivi."
    website: https://yuky2020.github.io/opensase/adr/0034-device-mesh/
---

## Il problema: cento chilometri per attraversare una stanza

Due colleghi alla stessa scrivania si scambiano un file. I due portatili sono sulla rete aziendale, quindi il
file sale fino all'Edge e torna giù. Funziona, ma il giro è assurdo.

Sarebbe meglio un collegamento **diretto**. Ci sono due ostacoli: trovarsi e fidarsi.

## Trovarsi: i due fori

Quasi tutti i dispositivi stanno dietro un router che traduce gli indirizzi, il NAT. Il router lascia uscire
tutto, ma fa entrare solo le risposte. Se entrambi sono dietro un NAT, nessuno può iniziare.

O meglio, nessuno può iniziare *da solo*. Quando A spedisce un pacchetto a B, il suo router si segna "aspetto
risposte da B". Se nello stesso momento B spedisce ad A, anche l'altro router apre il suo varco. I due
pacchetti trovano la strada aperta. Si chiama **hole punching**.

```mermaid
sequenceDiagram
    participant A as Portatile A
    participant C as Control Plane
    participant B as Portatile B
    A->>C: i miei indirizzi
    B->>C: i miei indirizzi
    C-->>A: B è qui, e puoi parlargli
    C-->>B: A è qui, e puoi parlargli
    A->>B: pacchetto (apre il varco di A)
    B->>A: pacchetto (apre il varco di B)
    Note over A,B: collegamento diretto
```

Serve qualcuno che presenti i due, e lo fa il Control Plane: raccoglie gli indirizzi e li consegna solo a chi
le regole autorizzano a parlarsi.

## Quando non funziona

Alcuni router assegnano una porta diversa per ogni destinazione. La porta annunciata non è quella vera, e il
pacchetto trova il muro. Esistono tecniche per indovinarla. OpenSASE per ora **non le usa**.

Si può permettere di rinunciare perché ha un'alternativa sicura. Prova prima la rete locale, poi gli indirizzi
pubblici. Se entro cinque secondi non risponde nessuno, il traffico continua a passare dall'Edge, e si riprova
due minuti dopo. L'utente vede al massimo un file più lento, mai un errore.

E siccome le applicazioni usano sempre lo stesso indirizzo interno, il percorso cambia senza che se ne
accorgano.

## Fidarsi: chi controlla adesso?

Questo è il punto che ha richiesto più attenzione. Finché tutto passava dall'Edge, era lui ad applicare le
regole. Su un collegamento diretto l'Edge **non vede niente**.

Non può farlo il mittente, perché un computer compromesso direbbe sempre di sì. Quindi controlla **chi
riceve**. Ogni dispositivo ha nel proprio documento firmato l'elenco di chi può raggiungerlo e su quali porte,
e scarta il resto.

La chiave del collegamento nasce dallo stesso scambio post-quantum delle sessioni con l'Edge, raccontato nel
[primo capitolo]({{< relref "post/opensase-wireguard-post-quantum" >}}). I due si presentano con i
certificati, e devono appartenere alla stessa organizzazione.

## Che cosa non copre

- **L'ispezione.** Niente antivirus né controllo dei dati sul collegamento diretto. Chi ne ha bisogno tiene
  tutto sull'Edge: i collegamenti diretti sono spenti in partenza.
- **Un ricevente compromesso.** Può accettare ciò che vuole. Ma riguarda solo lui, e chi gli scrive applica
  ancora le proprie regole.
- **I NAT difficili**, come quelli di molte reti mobili. Si resta sull'Edge.

## Lab

Due router in miniatura e tre tentativi. Salvate come `fori.py`:

```python
class Nat:
    """Traduce e lascia entrare solo chi è già stato contattato."""

    def __init__(self, simmetrico=False):
        self.simmetrico, self.porte, self.aperti = simmetrico, {}, set()

    def esce(self, porta, dest):
        chiave = (porta, dest) if self.simmetrico else porta
        # il NAT buono conserva la porta, quello simmetrico ne inventa una
        nuova = 40000 + len(self.porte) if self.simmetrico else porta
        fuori = self.porte.setdefault(chiave, nuova)
        self.aperti.add((fuori, dest))
        return fuori

    def entra(self, porta, mitt):
        return (porta, mitt) in self.aperti


def prova(nat_a, nat_b, insieme=True):
    """A e B conoscono solo l'indirizzo pubblico e la porta dichiarata."""
    a, b = ("A", 5000), ("B", 5000)
    pa = nat_a.esce(5000, b)
    if insieme:
        pb = nat_b.esce(5000, a)
        # secondo giro: i due fori sono aperti
        ok_b = nat_b.entra(5000, ("A", pa))
        ok_a = nat_a.entra(5000, ("B", pb))
        return "diretto" if ok_a and ok_b else "tramite Edge"
    return "diretto" if nat_b.entra(5000, ("A", pa)) else "tramite Edge"


print("solo A invia:             ", prova(Nat(), Nat(), insieme=False))
print("inviano tutti e due:      ", prova(Nat(), Nat()))
print("B dietro NAT simmetrico:  ", prova(Nat(), Nat(simmetrico=True)))
```

Eseguitelo con `python3 fori.py`:

```text
solo A invia:              tramite Edge
inviano tutti e due:       diretto
B dietro NAT simmetrico:   tramite Edge
```

La prima e la seconda riga usano gli stessi router. Cambia solo che, nella seconda, **scrivono entrambi**. Il
varco non si trova: si apre, da dentro, da tutte e due le parti.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> È una falla dei router?</summary>
<p>No. Il varco lo apre sempre chi sta dentro, e vale solo per l'indirizzo che ha contattato. Un estraneo non può
usarlo. È lo stesso meccanismo che fa funzionare le videochiamate dirette. E in ogni caso il NAT non è un
firewall: qui la protezione viene dalle chiavi e dalle regole.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Togliere un intermediario fa guadagnare velocità e fa perdere un punto di controllo. Il controllo non va
abbandonato: va spostato, e bisogna decidere dove.

I collegamenti diretti usano UDP, che non aspetta nessuno. Altre volte UDP deve viaggiare dentro qualcosa che
invece aspetta. Nel [prossimo capitolo]({{< relref "post/opensase-udp-connector" >}}) misuriamo quanto costa un pacchetto perso.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
