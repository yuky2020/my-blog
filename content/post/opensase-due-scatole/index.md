---
title: "Due scatole e una domanda: chi comanda?"
description: "La seconda macchina non raddoppia l'affidabilità: aggiunge il disaccordo. VRRP, split brain e un arbitro che ha l'ultima parola."
slug: "opensase-due-scatole"
date: 2026-12-23T20:12:00+01:00
lastmod: 2026-12-23T20:12:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Alta disponibilità
    - VRRP
    - Python
keywords:
    - "VRRP"
    - "split brain"
    - "high availability"
    - "failover"
image: "cover.png"
toc: true
links:
  - title: "ADR-0041 di OpenSASE"
    description: "Sedi, alta disponibilità e regole per host."
    website: https://yuky2020.github.io/opensase/adr/0041-branch-sites-ha-per-host-policy/
---

## Il problema: due scatole, un solo ufficio

Una sede si collega all'azienda con un Connector. Se si guasta, l'ufficio è isolato. La soluzione sembra
elementare: metterne due.

Ma due apparecchi che fanno la stessa cosa sollevano una domanda che uno solo non ha mai: **chi comanda
adesso?** E la versione peggiore: che cosa succede se rispondono "io" entrambi?

## Dentro l'ufficio: un indirizzo in prestito

I computer della sede conoscono un solo indirizzo a cui mandare il traffico. Non sanno scegliere tra due.

Le due scatole condividono allora un **indirizzo virtuale**. Lo tiene la principale, che ogni secondo circa
annuncia "ci sono". Se gli annunci smettono, la riserva se lo prende. È un protocollo classico, si chiama VRRP,
e il passaggio richiede circa tre secondi.

## Fuori dall'ufficio: chi riceve la posta

VRRP risolve metà del problema. L'altra metà è in direzione opposta: gli Edge devono sapere a **quale** scatola
consegnare il traffico diretto alla sede.

La scatola che prende il comando lo dichiara al Control Plane. Il Control Plane sposta i percorsi in
un'operazione unica, e gli Edge se ne accorgono alla sincronizzazione successiva.

```mermaid
flowchart LR
    PC["ico:portatile Ufficio"] --> V(("Indirizzo<br/>virtuale"))
    V --> A["ico:router Scatola A"]
    V -.-> B["ico:router Scatola B"]
    A == "tunnel" ==> E["ico:server Edge"]
    B -. "tunnel di riserva" .-> E
    B -- "ora comando io" --> C["ico:lucchetto Control Plane"]
    C -- "un solo attivo" --> E
    style C fill:#fde2e4,stroke:#e63946
```

Si poteva fare tutto dal Control Plane, senza VRRP. È stato scartato: i computer dell'ufficio hanno comunque
bisogno di un indirizzo solo, e una scadenza controllata da lontano è più lenta.

## Il cervello diviso

Ora il caso brutto. Si guasta il cavo *tra* le due scatole. Ognuna smette di sentire l'altra e conclude che è
morta. Entrambe si dichiarano principali. Si chiama **split brain**.

Con due archivi di dati sarebbe un disastro, perché ognuno scriverebbe la sua verità. Qui il danno è contenuto
da una scelta precisa: **le scatole non decidono, chiedono**. Per il Control Plane l'attivo di una sede è uno
solo. Ogni cambio aumenta un contatore, l'*epoca*, e finisce nel registro.

L'Edge accetta il traffico della sede solo da chi ha i percorsi. L'altro può credersi principale quanto vuole:
i suoi pacchetti vengono scartati. Lo split brain fa **perdere** traffico, non lo fa finire nel posto sbagliato.

## Il ping-pong

Rimane un fastidio. Se le due scatole continuano a rivendicare a turno, i percorsi rimbalzano e non funziona
nessuna delle due.

Il codice ha quindi un freno: subito dopo un cambio, una nuova richiesta viene ignorata, **purché** la scatola
attiva sia ancora viva. Se è davvero morta, il freno non si applica. È una riga di condizione, ma senza la
seconda metà il freno impedirebbe proprio il soccorso.

## Che cosa non copre

- **Le connessioni in corso.** Al passaggio cadono e vanno riaperte. Per un ufficio è accettabile, ed è
  documentato.
- **La linea Internet.** Due scatole sullo stesso cavo si isolano insieme.
- **Le reti che filtrano gli annunci.** Alcuni switch bloccano il multicast usato da VRRP, e le scatole si
  credono sole. Si può passare agli annunci diretti.

## Lab

Una sede, due scatole e un arbitro. Il freno al ping-pong non è simulato. Salvate come `arbitro.py`:

```python
class ControlPlane:
    def __init__(self):
        self.attivo, self.epoca = None, 0

    def rivendica(self, box):
        """Una sola transazione: l'ultimo che chiede vince."""
        if box != self.attivo:
            self.attivo, self.epoca = box, self.epoca + 1
        return self.epoca


class Edge:
    def __init__(self):
        self.rotte = {}

    def sincronizza(self, cp):
        self.rotte = {"10.40.0.0/24": cp.attivo}

    def accetta(self, box, rete="10.40.0.0/24"):
        return "passa" if self.rotte.get(rete) == box else "scartato"


def stato(titolo):
    print(f"{titolo:34} epoca {cp.epoca}  A: {edge.accetta('A'):9}"
          f" B: {edge.accetta('B')}")


cp, edge = ControlPlane(), Edge()
cp.rivendica("A")
edge.sincronizza(cp)
stato("tutto normale")

cp.rivendica("B")
stato("A muore, B rivendica")
edge.sincronizza(cp)
stato("l'Edge si aggiorna")

# Il cavo tra i due si stacca: entrambi si credono il principale
cp.rivendica("A")
cp.rivendica("B")
edge.sincronizza(cp)
stato("due principali insieme")
```

Eseguitelo con `python3 arbitro.py`:

```text
tutto normale                      epoca 1  A: passa     B: scartato
A muore, B rivendica               epoca 2  A: passa     B: scartato
l'Edge si aggiorna                 epoca 2  A: scartato  B: passa
due principali insieme             epoca 4  A: scartato  B: passa
```

La seconda riga mostra la finestra scomoda: B ha già il comando, ma l'Edge non lo sa ancora e continua a
fidarsi di A. Dura fino alla sincronizzazione seguente. È il tempo che si percepisce come "la rete è andata via
un momento".

L'ultima riga è quella che conta: due scatole convinte di comandare, **una sola** che passa.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché "vince l'ultimo che chiede" e non il primo?</summary>
<p>Perché chi chiede per ultimo ha l'informazione più recente. Se vincesse il primo, una scatola guasta che non
risponde più manterrebbe il comando per sempre, e servirebbe comunque una scadenza. Con l'ultimo, il guasto si
risolve da solo, e il freno evita gli abusi.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Aggiungere un secondo apparecchio non raddoppia l'affidabilità. Aggiunge un modo nuovo di guastarsi, il
disaccordo. L'affidabilità arriva quando si stabilisce chi ha l'ultima parola.

Le due scatole ora vanno d'accordo, ma escono dalla stessa fibra. Nel [prossimo capitolo]({{< relref "post/opensase-due-linee" >}}) aggiungiamo una seconda linea, e
impariamo a non cambiare idea troppo in fretta.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
