---
title: "Il certificato rubato che si rinnovava da solo"
description: "Certificati da 24 ore, rinnovo automatico, revoca: sembrava tutto a posto. Poi un test ha usato il certificato vecchio. Tre falle di OpenSASE, come sono state trovate e corrette."
slug: "opensase-certificato-rubato"
date: 2026-12-23T12:20:00+01:00
lastmod: 2026-12-23T12:20:00+01:00
categories:
    - Security
    - Networking
tags:
    - OpenSASE
    - PKI
    - mTLS
    - Zero Trust
keywords:
    - certificati a vita breve
    - rinnovo certificati
    - mTLS
    - security testing
    - OpenSASE
image: "cover.png"
toc: true
links:
  - title: "Il rapporto dei test del 20 novembre 2026"
    description: "Tutte le verifiche e le dieci falle, con le correzioni."
    website: https://github.com/yuky2020/opensase/blob/main/docs/security/sectest-2026-11-20.md
  - title: "La correzione di ST-01 e ST-02"
    description: "Il commit bf1bc2a."
    website: https://github.com/yuky2020/opensase/commit/bf1bc2a
  - title: "La correzione di ST-10"
    description: "Il commit 87df54f."
    website: https://github.com/yuky2020/opensase/commit/87df54f
---

## Il 20 novembre

Il 20 novembre 2026 OpenSASE diventa pubblico. La sera stessa parte una prova precisa: un agente AI con
il compito di attaccarlo, come farebbero un client ostile o chi ha rubato un portatile. Ogni attacco
diventa un test ripetibile.

Primo risultato: 96 verifiche, 85 superate, 9 falle. Nessuna di gravità alta. Due, però, messe insieme
raccontano una storia che vale la pena seguire, perché può capitare a chiunque usi
[certificati a vita breve]({{< relref "post/internal-pki-acme-step-ca" >}}).

## La difesa, sulla carta

Ogni dispositivo ha un certificato che dura al massimo 24 ore. Prima della scadenza genera una chiave
nuova e chiede un nuovo certificato, presentando quello corrente. Il Control Plane annota il numero di
serie nuovo e da quel momento rifiuta il vecchio.

Se qualcuno copia chiave e certificato, il furto dovrebbe valere fino al rinnovo successivo. Dovrebbe.

## Falla 1: l'Edge non lo sapeva

Il test rinnova il certificato, poi si presenta con quello vecchio.

- Il **Control Plane** risponde 403. Giusto.
- L'**Edge** risponde 200, assegna un indirizzo e apre il tunnel.

L'Edge controllava la catena di firme e il nome del dispositivo, entrambi validi. Nessuno gli aveva mai
comunicato quale fosse il numero di serie corrente. La regola esisteva in un componente, mentre il
traffico passava dall'altro.

La correzione (ST-01) è un campo in più nell'elenco dei dispositivi che l'Edge riceve: il seriale valido
adesso.

## Falla 2: il vecchio certificato poteva rinnovarsi

Questa nasce da una gentilezza. Il dispositivo chiede il rinnovo, il Control Plane emette il certificato,
ma la risposta si perde. Il dispositivo ha in mano solo quello vecchio, che ora è superato: resterebbe
chiuso fuori.

Per evitarlo, il server ricordava anche il seriale **precedente** e gli permetteva di rinnovare ancora.
Ragionevole. Mancava però una domanda: *fino a quando?*

```mermaid
sequenceDiagram
    participant D as Dispositivo
    participant CP as Control Plane
    participant L as Ladro (ha il cert. 1)
    D->>CP: rinnovo con il cert. 1
    CP->>D: cert. 2
    D->>CP: uso il cert. 2, tutto bene
    L->>CP: rinnovo con il cert. 1
    Note over CP: "sarà una risposta persa"
    CP->>L: cert. 3, ora è quello corrente
    D->>CP: uso il cert. 2
    CP->>D: 403
```

Il ladro parte da un certificato già scartato e finisce con quello buono. Il proprietario è fuori. Da lì
il ladro rinnova all'infinito, come un dispositivo qualunque: la scadenza di 24 ore non lo ferma più.

La correzione (ST-02) sfrutta un'informazione che il server aveva già. Se il dispositivo si presenta con
il certificato **nuovo**, la risposta non si è persa. In quel momento il seriale precedente si può
dimenticare.

Il caso della risposta persa funziona ancora. La finestra per abusarne si chiude al primo uso del
certificato nuovo.

## Falla 3: trovata controllando le correzioni

Corrette le falle, la prova si ripete. E ne spunta un'altra.

Il ladro apre il tunnel con il certificato 1 *prima* del rinnovo. Il dispositivo rinnova, l'Edge riceve il
seriale nuovo... e il tunnel resta su. Il controllo avveniva solo all'apertura della sessione, non sulle
sessioni già aperte.

Anche qui la soluzione immediata, chiudere subito, era sbagliata. Un dispositivo onesto che ha appena
rinnovato si trova nella stessa identica situazione: tunnel vecchio, certificato nuovo. Chiudere subito
vorrebbe dire interrompere tutti a ogni rinnovo.

Il dispositivo onesto, però, rifà la sessione ogni 10 minuti, quando ruota la
[chiave post-quantum]({{< relref "post/opensase-wireguard-post-quantum" >}}), e lì presenta il certificato
nuovo. Quindi (ST-10) l'Edge annota il seriale di ogni sessione e, se resta superato per più di una
rotazione più un minuto, la chiude. Undici minuti invece di un massimo di 24 ore.

Con una revoca esplicita il tunnel cadeva già prima della correzione. Questo caso riguarda chi è stato
derubato e non lo sa.

## Tre falle, una sola causa

| Falla | La regola c'era | Dove mancava |
|---|---|---|
| ST-01 | certificato superato = rifiutato | sull'Edge |
| ST-02 | il precedente può riprovare | un limite a quando |
| ST-10 | l'Edge controlla il seriale | sulle sessioni già aperte |

La crittografia ha funzionato sempre. A mancare era ogni volta la stessa cosa: applicare la regola in
tutti i posti e in tutti i momenti in cui serve.

Una nota sul metodo, perché è la parte più riutilizzabile. Un test che si aspetta un rifiuto è
pericoloso: passa anche se il server è spento. Perciò ogni verifica della suite ha un **controllo
positivo**: il rifiuto conta solo se la stessa prova ha dimostrato di saper vedere anche un successo. Non
è teoria: in una delle esecuzioni un test è risultato superato per il motivo sbagliato, e da allora
quelle verifiche accettano solo un 403 esplicito.

## Lab

La falla 2 si riproduce in poche righe di Python, senza rete né certificati veri. Salvate come
`renew.py`:

```python
import itertools


class Registro:
    """Registro minimo dei certificati: un seriale corrente e il precedente."""

    def __init__(self, corretto):
        self.corretto = corretto
        self.seriali = itertools.count(1)
        self.corrente = next(self.seriali)
        self.precedente = None

    def usa(self, seriale):
        if seriale != self.corrente:
            return False
        if self.corretto:
            self.precedente = None  # il nuovo funziona: il vecchio non serve più
        return True

    def rinnova(self, seriale):
        if seriale == self.corrente:
            self.precedente = seriale
        elif seriale != self.precedente:
            return None
        self.corrente = next(self.seriali)
        return self.corrente


for corretto in (False, True):
    r = Registro(corretto)
    rubato = r.corrente                    # l'attaccante copia il certificato 1
    r.rinnova(rubato)                      # il dispositivo rinnova: risposta persa
    legittimo = r.rinnova(rubato)          # riprova col vecchio: deve funzionare
    assert r.usa(legittimo)                # e usa quello nuovo
    preso = r.rinnova(rubato)              # ora ci prova l'attaccante
    print("corretto" if corretto else "difettoso",
          "| attaccante ottiene:", preso,
          "| il proprietario entra:", r.usa(legittimo))
```

Eseguitelo con `python3 renew.py`:

```text
difettoso | attaccante ottiene: 4 | il proprietario entra: False
corretto | attaccante ottiene: None | il proprietario entra: True
```

La differenza è una riga, `self.precedente = None`. Provate a toglierla da `usa` e a metterla invece in
`rinnova`: l'attacco fallisce ancora, ma si rompe il caso della risposta persa e lo script si ferma con un `AssertionError`.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> e se il ladro rinnova prima che il proprietario usi il certificato nuovo?</summary>
<p>Allora vince lui la corsa, e la correzione non lo impedisce. Se due parti hanno la stessa chiave, il
server non ha modo di sapere quale sia quella legittima. Cambia però l'effetto: il dispositivo vero viene
rifiutato subito, quindi il furto si nota invece di restare nascosto. A quel punto servono la revoca e una
nuova registrazione. Per prevenire il furto bisogna impedire la copia della chiave, custodendola in un
hardware che non la lascia uscire, come un TPM.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Se rinnovate certificati in automatico, tre domande bastano per trovare questi problemi in casa vostra:

1. Chi verifica che un certificato sia ancora quello **corrente**, oltre che firmato e non scaduto?
2. Un certificato superato può ottenerne uno nuovo? Fino a quando?
3. Che cosa succede alle connessioni aperte prima del rinnovo?

Le dieci falle di quel giorno sono tutte chiuse, e i test sono rimasti nella suite. Nel
[prossimo capitolo]({{< relref "post/opensase-wireguard-tls-443" >}}) si esce dal laboratorio: una rete d'albergo che blocca UDP, e un tunnel che deve funzionare lo stesso.
La mappa completa è nella [pagina della serie]({{< relref "post/opensase-la-serie" >}}).
