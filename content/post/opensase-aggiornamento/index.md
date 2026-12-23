---
title: "Scarica un file ed eseguilo da amministratore"
description: "È la descrizione di un attacco e di un aggiornamento automatico. I tre controlli che li distinguono, e perché ne servono tre."
slug: "opensase-aggiornamento"
date: 2026-12-23T20:19:00+01:00
lastmod: 2026-12-23T20:19:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Supply chain
    - Sigstore
    - Python
keywords:
    - "aggiornamento sicuro"
    - "Sigstore"
    - "cosign keyless"
    - "downgrade attack"
image: "cover.png"
toc: true
links:
  - title: "ADR-0043 di OpenSASE"
    description: "Gli aggiornamenti dei Client."
    website: https://yuky2020.github.io/opensase/adr/0043-client-updates/
---

## Il problema: il comando più pericoloso che c'è

"Scarica un file da Internet ed eseguilo con i permessi massimi." Detta così, è la descrizione di un attacco. È
anche, parola per parola, quello che fa un aggiornamento automatico.

Su Windows il servizio di OpenSASE gira con privilegi elevati e può aggiornarsi da solo. Se qualcuno riesce a
fargli installare il file sbagliato, non conquista un computer: conquista **tutti quelli dell'azienda**, con lo
strumento che doveva proteggerli.

L'alternativa, non aggiornare, è peggiore. I difetti corretti e mai installati restano difetti.

## Primo controllo: il file è intero?

Accanto a ogni versione c'è un elenco di impronte. Si scarica il file, si calcola l'impronta, si confronta.

Protegge dagli scaricamenti rotti. Contro un attaccante serve a poco: chi può sostituire il file può sostituire
anche l'elenco, che sta nello stesso posto.

## Secondo controllo: chi lo dice?

L'elenco va quindi **firmato**. Di solito vuol dire una chiave privata custodita da qualcuno, che prima o poi
finisce su un portatile, in un backup, in una chat.

OpenSASE usa un'altra strada, *keyless*: nessuna chiave da custodire. La firma dimostra che l'elenco è stato
prodotto da **quel processo di rilascio**, in **quel repository**, per **quella versione**. Lo certifica la
piattaforma che ha eseguito la compilazione, e la firma finisce in un registro pubblico che chiunque può
controllare.

```mermaid
flowchart LR
    G["ico:ingranaggi Processo di rilascio"] -- "firma con la sua identità" --> S["ico:documento Elenco impronte"]
    S --> W{"Servizio Windows"}
    M["ico:pacchetto Programma"] --> W
    W -- "firma, impronta<br/>e versione giuste" --> I["ico:ok Installa"]
    W -- "qualcosa non torna" --> N["ico:stop Rifiuta"]
    style W fill:#fde2e4,stroke:#e63946
```

Il dettaglio che conta è *quella versione*. L'identità attesa contiene il numero: per installare la 1.2.0 serve
la firma del rilascio 1.2.0, non una firma qualsiasi del progetto.

## Terzo controllo: è davvero più nuovo?

Resta un trucco elegante. L'attaccante non falsifica niente: ripropone una versione **vecchia e autentica**, con
un difetto noto. La firma è valida, l'impronta pure.

Si chiama *downgrade*. La difesa è una riga: se la versione proposta non è più recente di quella installata, si
rifiuta. E chi prova a spacciare la 1.0.0 per 1.2.0 trova il controllo precedente, perché l'identità firmata
porta il numero vero.

## Quando farlo

Un aggiornamento riavvia il servizio. Farlo durante una riunione è il modo migliore per farsi disattivare. Di
base è spento: l'utente vede un avviso, non bloccante, una volta per versione. L'amministratore può impostare una
finestra notturna.

Durante l'installazione il [kill switch]({{< relref "post/opensase-kill-switch" >}}) resta attivo. Il computer
non esce mai senza protezione, nemmeno in quel minuto.

Su Linux e Android il programma avvisa e basta. Su Linux gli aggiornamenti sono compito del gestore di pacchetti, e
scavalcarlo creerebbe più problemi di quanti ne risolva.

## Che cosa non copre

- **Un repository compromesso.** Se qualcuno riesce a pubblicare una versione dal processo vero, la firma è
  autentica. Il registro pubblico permette di accorgersene, non di impedirlo.
- **La firma di Windows.** L'installatore non ha ancora la firma commerciale che Windows si aspetta, quindi alla
  prima installazione a mano può comparire un avviso.
- **Il primo scaricamento.** Tutto questo vale per gli aggiornamenti. La prima volta tocca a voi
  [verificare il file](https://yuky2020.github.io/opensase/kb/verify-a-download/).

## Lab

I tre controlli e quattro attacchi. L'identità di chi firma è una semplice stringa: la verifica crittografica vera
la fa una libreria. Salvate come `aggiorna.py`:

```python
import hashlib

RADICE = "https://github.com/yuky2020/opensase/.github/workflows/release.yml@refs/tags/v"


def numeri(v):
    return tuple(int(p) for p in v.split("."))


def aggiorna(attuale, nuova, rilascio):
    """rilascio: file, elenco di impronte, identità che ha firmato l'elenco."""
    if numeri(nuova) <= numeri(attuale):
        return "rifiutato: non è più recente"
    if rilascio["firmato_da"] != RADICE + nuova:
        return "rifiutato: firma di qualcun altro"
    attesa = rilascio["impronte"].get(f"opensase-{nuova}-x64.msi")
    if hashlib.sha256(rilascio["file"]).hexdigest() != attesa:
        return "rifiutato: il file non corrisponde"
    return "installato"


def rilascio(v, contenuto, firmato_da=None):
    impronta = hashlib.sha256(contenuto).hexdigest()
    return {"file": contenuto, "impronte": {f"opensase-{v}-x64.msi": impronta},
            "firmato_da": firmato_da or RADICE + v}


buono = rilascio("1.2.0", b"programma vero")
print("aggiornamento onesto:   ", aggiorna("1.1.0", "1.2.0", buono))

scambiato = dict(buono, file=b"programma del ladro")
print("solo il file cambiato:  ", aggiorna("1.1.0", "1.2.0", scambiato))

altro = "https://github.com/ladro/copia/.github/workflows/release.yml@refs/tags/v1.2.0"
rifatto = rilascio("1.2.0", b"programma del ladro", altro)
print("file e impronte rifatti:", aggiorna("1.1.0", "1.2.0", rifatto))

vecchio = rilascio("1.0.0", b"programma vero, con un difetto noto")
print("vecchia versione vera:  ", aggiorna("1.1.0", "1.0.0", vecchio))
finta = dict(vecchio, impronte={"opensase-1.2.0-x64.msi":
                                hashlib.sha256(vecchio["file"]).hexdigest()})
print("vecchia, detta 1.2.0:   ", aggiorna("1.1.0", "1.2.0", finta))
```

Eseguitelo con `python3 aggiorna.py`:

```text
aggiornamento onesto:    installato
solo il file cambiato:   rifiutato: il file non corrisponde
file e impronte rifatti: rifiutato: firma di qualcun altro
vecchia versione vera:   rifiutato: non è più recente
vecchia, detta 1.2.0:    rifiutato: firma di qualcun altro
```

Ogni attacco viene fermato da un controllo diverso. Provate a toglierne uno: ce n'è sempre un altro che *non*
basta a sostituirlo.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non affidarsi e basta a HTTPS?</summary>
<p>HTTPS garantisce che state parlando con il server giusto. Non dice nulla su che cosa quel server contiene. Se
qualcuno sostituisce il file sul server, o se l'azienda usa una copia interna, HTTPS consegna il file sbagliato
in modo impeccabile. La firma segue il file ovunque si trovi.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Tre domande, una per ogni modo di imbrogliare: è intero, viene da chi dice, è più nuovo. Nessuna è difficile.
La parte difficile è ricordarsi che servono tutte e tre.

Con questo si chiude il secondo giro di *Dentro OpenSASE*. Siamo partiti da una parola scritta male e siamo
arrivati a un programma che sostituisce sé stesso. Il filo è sempre lo stesso: chi decide, con quali
informazioni, e che cosa succede quando mancano.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
