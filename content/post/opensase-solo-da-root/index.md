---
title: "La 1.0.0 che funzionava solo da root: storie di release"
description: "Tutti i controlli verdi, cinque sistemi provati a mano, e l'app su Linux non si collegava. Tre problemi di rilascio di OpenSASE e che cosa hanno in comune."
slug: "opensase-solo-da-root"
date: 2026-12-23T13:18:00+01:00
lastmod: 2026-12-23T13:18:00+01:00
categories:
    - DevOps
    - Security
tags:
    - OpenSASE
    - Linux
    - systemd
    - Hardening
keywords:
    - CAP_CHOWN
    - CapabilityBoundingSet
    - systemd hardening
    - release engineering
    - errori ignorati
image: "cover.png"
toc: true
links:
  - title: "La correzione nella 1.0.1"
    description: "Una capability, un avviso e un testo più chiaro."
    website: https://github.com/yuky2020/opensase/commit/cc52729
  - title: "I requisiti di una release"
    description: "Che cosa deve superare ogni versione di OpenSASE."
    website: https://yuky2020.github.io/opensase/release-quality-bar/
  - title: "ADR-0038 di OpenSASE"
    description: "Come si numerano e si supportano le versioni."
    website: https://yuky2020.github.io/opensase/adr/0038-release-and-support-policy/
---

## Il 6 dicembre

La versione 1.0.0 di OpenSASE esce il 6 dicembre 2026. Dietro ha cinque release candidate, i test
automatici, la suite di sicurezza e una lista di prove manuali superata su Debian, Fedora, Arch, Windows e
Android.

La versione 1.0.1 esce **lo stesso giorno**. Su Linux l'app e il comando `opensase` funzionavano solo per
root.

## Una riga di troppo nella sicurezza

Su Linux il lavoro è diviso in due. Un servizio privilegiato, `opensased`, gestisce tunnel e firewall. L'app
gira come utente normale e gli parla attraverso un socket, un file speciale:

```text
/run/opensase/opensased.sock    srw-rw----   root   opensase
```

Il gruppo `opensase` può usarlo, gli altri no. All'avvio il servizio, che è root, crea il file e lo consegna
al gruppo.

Ma un servizio root può fare molto più del necessario, e una buona pratica è togliergli tutto il resto. Con
[systemd]({{< relref "post/systemd-hardening-servizi" >}}) si elencano le sole
[capability]({{< relref "post/capabilities-linux" >}}) che servono. L'elenco conteneva quella per gestire la
rete. Mancava `CAP_CHOWN`, quella per **cambiare il proprietario di un file**.

Da quel momento il servizio era root, ma un root che non può consegnare un file a un gruppo. Il socket
restava `root:root`.

## Perché nessuno se n'è accorto

Il kernel aveva risposto con un errore chiarissimo: *operazione non permessa*. Il programma l'aveva ricevuto
e **ignorato**.

Così il guasto si è spostato. Il servizio partiva, il suo stato era verde, il log era pulito. A fallire era
l'app, dall'altra parte del socket, con un messaggio che diceva "il servizio non è in esecuzione". Falso, e
capace di mandare chiunque a cercare nel posto sbagliato.

La lista di prove manuali non conteneva la domanda giusta. L'ha trovata una verifica nata per altro: l'app
grafica provata su una Fedora con Wayland, da utente normale.

La correzione ha tre parti, e la prima è la meno interessante:

1. aggiungere `CAP_CHOWN` all'elenco;
2. **scrivere un avviso** quando la consegna fallisce;
3. spiegare nell'app come entrare nel gruppo `opensase`.

Il punto 1 risolve questo bug. Il punto 2 fa durare cinque minuti il prossimo.

## Il compilatore che cambia da solo

La stessa notte c'era stato un altro intoppo. Prima di pubblicare, il processo di rilascio controlla che la
compilazione non modifichi i file del repository: quello che si pubblica deve essere quello che si è scritto.
Il controllo fallì, senza che nessuno avesse toccato nulla.

La compilazione usava "l'ultima versione stabile" di Flutter, e ne era appena uscita una nuova. Generava un
file di traduzione leggermente diverso da quello salvato. Bastò indicare una versione precisa.

"Ultima versione" non è una versione. È una variabile che cambia qualcun altro, nel momento che sceglie lui.
Qui un controllo severo ha trasformato una differenza invisibile in un errore evidente, ed è il motivo per
averlo. Se il tema vi interessa, continua in
[SBOM e trasparenza]({{< relref "post/sbom-trasparenza" >}}).

## Il numero di versione che non basta

Il terzo caso è di Windows. L'installatore non conosce le release candidate: per lui `1.0.0-rc.5` e `1.0.0`
sono entrambe `1.0.0`. Chi aveva provato una candidata e installava la versione finale non stava
aggiornando, per Windows era già a posto.

Qui non c'è stata una correzione, solo una riga nelle note: disinstallate la candidata prima. A volte la
risposta onesta è documentare.

## Che cosa hanno in comune

| Caso | Che cosa sembrava | Dov'era il problema |
|---|---|---|
| Socket di root | servizio attivo, app rotta | un errore ricevuto e scartato |
| Flutter | nessuno ha cambiato nulla | una dipendenza senza versione |
| Installatore | versione già installata | due sistemi che contano in modo diverso |

Nessuno è un errore di logica, e nessuno sarebbe emerso rileggendo il codice riga per riga. Vivono **tra**
i pezzi: tra il servizio e systemd, tra il codice e chi lo compila, tra due modi di numerare.

## Che cosa non risolve

- **Provare tutto è impossibile.** Aggiungere una voce alla lista protegge da questo bug, non dal prossimo.
- **Solo l'ultima versione è supportata.** Con un solo manutentore non ci sono correzioni per le versioni
  vecchie. Chi installa OpenSASE deve aggiornarlo, ed è scritto nelle regole del progetto.
- **Un avviso nel log va letto.** Se nessuno guarda, resta un errore ignorato con una data accanto.

## Lab

Riproduciamo il socket. Il programma prova a consegnarlo a un gruppo di cui non fate parte, proprio come un
root senza `CAP_CHOWN`. Eseguitelo da utente normale. Salvate come `socket_gruppo.py`:

```python
import grp
import os
import socket
import stat
import tempfile

percorso = os.path.join(tempfile.mkdtemp(), "demone.sock")
s = socket.socket(socket.AF_UNIX)
s.bind(percorso)
os.chmod(percorso, 0o660)                 # leggibile da proprietario e gruppo


def consegna(gruppo, avvisa):
    try:
        os.chown(percorso, -1, grp.getgrnam(gruppo).gr_gid)
    except PermissionError as e:
        if avvisa:
            print(f"  ATTENZIONE: socket non consegnato a '{gruppo}': {e.strerror}")


def stato():
    st = os.stat(percorso)
    mio = grp.getgrgid(os.getegid()).gr_name
    gruppo = grp.getgrgid(st.st_gid).gr_name
    print("  permessi", stat.filemode(st.st_mode), "- gruppo", "invariato" if gruppo == mio else gruppo)


print("versione silenziosa:")
consegna("daemon", avvisa=False)
stato()
print("versione che avvisa:")
consegna("daemon", avvisa=True)
stato()
```

Eseguitelo con `python3 socket_gruppo.py`:

```text
versione silenziosa:
  permessi srw-rw---- - gruppo invariato
versione che avvisa:
  ATTENZIONE: socket non consegnato a 'daemon': Operation not permitted
  permessi srw-rw---- - gruppo invariato
```

Il risultato finale è identico: in entrambi i casi il gruppo non è cambiato. Quello che cambia è se
qualcuno lo sa.

Per controllare i vostri servizi c'è un comando che mostra quali capability restano a un'unità:

```bash
systemctl show NOME.service -p CapabilityBoundingSet
```

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> non era meglio far fallire l'avvio del servizio?</summary>
<p>Dipende da cosa resta utilizzabile. Qui root poteva ancora usare tutto, e un server senza app grafica
funzionava benissimo: fermare il tunnel per un problema di gruppo sarebbe stato peggio. Si può continuare
con meno funzioni, ma non in silenzio. Il criterio: se il guasto toglie sicurezza, fermarsi; se toglie
comodità, proseguire e dirlo.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Togliere privilegi è giusto, e ogni privilegio tolto può rompere qualcosa. Le due cose convivono solo se il
programma racconta che cosa non è riuscito a fare.

Ignorare un errore è comodo, e non è l'unico modo in cui un sistema può mentire. Nel [prossimo capitolo]({{< relref "post/opensase-segreti-sul-disco" >}}) un
database dichiara di aver cifrato un segreto, mentre sul disco è ancora leggibile. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
