---
title: "Un amministratore, la rete di qualcun altro: i confini tra tenant"
description: "Un campo di configurazione innocuo può trasformare un server condiviso in una spia. Due falle vere di OpenSASE, dal DNS all'accesso con OIDC, e il modo giusto di controllare un indirizzo."
slug: "opensase-confini-tenant"
date: 2026-12-23T13:19:00+01:00
lastmod: 2026-12-23T13:19:00+01:00
categories:
    - Security
    - Networking
tags:
    - OpenSASE
    - Zero Trust
    - OIDC
    - DNS
keywords:
    - SSRF
    - multi-tenant
    - DNS rebinding
    - confused deputy
    - isolamento tenant
image: "cover.png"
toc: true
links:
  - title: "ADR-0063 di OpenSASE"
    description: "Le zone DNS inoltrate attraverso un Connector."
    website: https://yuky2020.github.io/opensase/adr/0063-dns-zones-through-a-connector/
  - title: "Il controllo sugli indirizzi"
    description: "Il file oidcdial.go, una sessantina di righe."
    website: https://github.com/yuky2020/opensase/blob/main/internal/controlplane/oidcdial.go
  - title: "OWASP, prevenire SSRF"
    description: "La scheda di riferimento sull'argomento."
    website: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
---

## Il problema: inquilini nello stesso palazzo

Una sola installazione di OpenSASE può ospitare più organizzazioni, i **tenant**. Ognuna ha i propri
utenti, le proprie regole e il proprio amministratore, ma i server sono gli stessi.

Il primo confine è evidente: chi amministra Acme non deve leggere i dati di Globex. All'inizio non c'era
nemmeno quello. Il primo test di sicurezza trovò che esisteva **un solo token di amministrazione**, valido
per tutti. Il giorno dopo ogni tenant aveva i propri.

Il secondo confine è più subdolo, e riguarda qualcuno che nell'elenco dei tenant non c'è: **chi gestisce i
server**.

## Falla 1: un server DNS a scelta

Un'azienda ha nomi interni, per esempio `ad.example.com`, che conosce solo il suo server DNS. L'amministratore
può quindi dire: "per questa zona, chiedi a quest'altro server". A chiedere era l'Edge.

Provate a leggere la stessa frase con occhi diversi. *L'amministratore di un tenant sceglie un indirizzo, e
l'Edge ci manda pacchetti e riporta la risposta.* E se l'indirizzo è `127.0.0.11`?

Quello è il DNS interno di Docker sulla macchina **di chi gestisce il servizio**. Il cliente poteva
interrogarlo e leggere i nomi della rete dell'operatore.

```mermaid
flowchart LR
    A["Admin di Acme"] -- "server DNS:<br/>127.0.0.11" --> CP["Control Plane"]
    CP --> E["Edge condiviso"]
    E -- "query" --> D[("DNS interno<br/>dell'operatore")]
    D -- "risposta" --> E
    E -- "risposta" --> A
    style D fill:#fde2e4,stroke:#e63946
```

La cosa istruttiva è che una difesa esisteva già. L'Edge ha una lista di indirizzi vietati, e il traffico
dei dispositivi la rispetta. Ma questa query non era traffico di un dispositivo: era l'Edge stesso a farla.
Il controllo stava sulla porta principale, e questa era la porta di servizio.

## Falla 2: un fornitore di identità a scelta

Stesso schema, altro componente. Un tenant può far accedere i propri amministratori con il fornitore di
identità aziendale, tramite OIDC. Basta indicarne l'indirizzo, e
il Control Plane ci si collega per leggere configurazione e chiavi.

*L'amministratore di un tenant sceglie un indirizzo, e il Control Plane ci si collega.* È la stessa frase.

Questo tipo di falla ha un nome: **SSRF**, *server-side request forgery*. L'attaccante non raggiunge la
rete interna, ma convince un server che la raggiunge a bussare al posto suo. Nel cloud il bersaglio
preferito è `169.254.169.254`, l'indirizzo da cui una macchina virtuale può leggere le proprie credenziali.

## Come non si controlla un indirizzo

La prima idea è guardare il testo: se c'è scritto `10.0.0.5` o `localhost`, rifiuta. Si aggira in un
minuto. Registro un dominio, lo faccio puntare a `10.0.0.5` e scrivo il nome.

La seconda idea è risolvere il nome e controllare il risultato. Meglio, ma c'è ancora un buco. Il programma
risolve per controllare, poi la libreria HTTP risolve **di nuovo** per collegarsi. Se il DNS è mio, alla
prima domanda rispondo con un indirizzo pubblico e alla seconda con uno privato. Si chiama [DNS rebinding]({{< relref "post/dns-rebinding-attacks" >}}).

Resta anche il caso dei redirect: l'indirizzo iniziale è a posto, ma la risposta dice "vai a
`http://10.0.0.5`".

Le tre scappatoie hanno la stessa causa: si controlla una cosa e se ne usa un'altra. La soluzione è
controllare **nell'istante in cui ci si collega**, sull'indirizzo a cui ci si sta collegando:

```go
d := &net.Dialer{Control: func(_, address string, _ syscall.RawConn) error {
	ap, err := netip.ParseAddrPort(address)
	if err != nil {
		return errOIDCAddrDisallowed
	}
	return checkOIDCAddr(ap.Addr(), allowPrivate)
}}
```

In Go la funzione `Control` viene chiamata dopo la risoluzione del nome e prima della connessione. Qualunque
strada abbia fatto la richiesta, nome, redirect o risposta che cambia, deve passare da qui.

Chi ha davvero un fornitore di identità interno può autorizzarlo, ma lo decide **l'operatore**, con
un'opzione all'avvio. Non il tenant. Gli indirizzi link-local, dove stanno le credenziali del cloud, restano
vietati in ogni caso.

## Per il DNS, cambiare chi fa la domanda

Con il DNS un controllo sugli indirizzi non bastava. I server DNS aziendali *sono* su indirizzi privati:
vietarli tutti voleva dire togliere la funzione.

L'errore era più in alto. La rete interna del cliente è quella del cliente, non quella dell'Edge. E il
componente che vive laggiù c'era già: è il
[Connector]({{< relref "post/opensase-connector-ztna" >}}).

Adesso la domanda fa questo giro: client, Edge, Connector, server DNS aziendale. Se il tenant scrive
`127.0.0.11`, non raggiunge la rete di nessun altro, e il Connector rifiuta comunque quell'indirizzo.
Senza un Connector, l'Edge accetta solo server pubblici.

È costato una modifica scomoda. Chi inoltrava zone a un server privato deve ora scegliere un Connector, e
finché non lo fa quella zona non si risolve. Le note della 1.1.0 lo segnalano come "Action needed".

## I confini che perdono informazioni

Non serve leggere i dati di un altro per imparare qualcosa. Altri due casi dallo stesso progetto:

- **404 e non 403.** Se chiedo un tenant che non è mio, la risposta è "non esiste", identica a quella per
  un nome inventato. Con un "vietato" potrei scoprire chi sono gli altri clienti provando i nomi.
- **Un errore troppo gentile.** Quando due sottoreti si sovrapponevano, il messaggio spiegava con quale
  dispositivo e quale sede. Utile, finché la sede è di un altro tenant. Ora non lo dice più.

## Che cosa non copre

- **Il traffico verso indirizzi pubblici.** Un tenant può ancora far collegare il Control Plane a un server
  pubblico a sua scelta. È inevitabile se deve indicare un fornitore di identità.
- **L'operatore.** Chi gestisce i server ha accesso alle macchine e ai database. Questi confini separano i
  tenant tra loro e proteggono l'operatore, non proteggono dall'operatore.
- **Chi non aggiorna.** Le correzioni sono nella 1.1.0. Con una versione precedente e più tenant, il
  problema c'è.

## Lab

Tre modi di controllare un indirizzo, con un finto DNS. Salvate come `ssrf.py`:

```python
import ipaddress

# Un finto DNS: il nome è innocuo, l'indirizzo no
DNS = {
    "login.esempio.it": ["8.8.8.8"],
    "idp.attaccante.it": ["10.0.0.5"],
    "metadata.attaccante.it": ["169.254.169.254"],
}


def controllo_sul_nome(host):
    """Il controllo ingenuo: guarda solo la stringa."""
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        return host != "localhost"


def controllo_sull_indirizzo(host):
    """Guarda dove ci si collega davvero, dopo il DNS."""
    return all(ipaddress.ip_address(a).is_global for a in DNS[host])


for host in DNS:
    print(f"{host:24} nome: {'ok' if controllo_sul_nome(host) else 'no'}"
          f"   indirizzo: {'ok' if controllo_sull_indirizzo(host) else 'no'}")

# DNS rebinding: la prima risposta è pubblica, la seconda no
risposte = iter(["8.8.8.8", "10.0.0.5"])
risolvi = lambda: next(risposte)

if ipaddress.ip_address(risolvi()).is_global:      # controllo
    print("rebinding, due risoluzioni: mi collego a", risolvi())   # uso

risposte = iter(["8.8.8.8", "10.0.0.5"])
ip = risolvi()                                      # una sola risoluzione
if ipaddress.ip_address(ip).is_global:
    print("rebinding, una risoluzione: mi collego a", ip)
```

Eseguitelo con `python3 ssrf.py`:

```text
login.esempio.it         nome: ok   indirizzo: ok
idp.attaccante.it        nome: ok   indirizzo: no
metadata.attaccante.it   nome: ok   indirizzo: no
rebinding, due risoluzioni: mi collego a 10.0.0.5
rebinding, una risoluzione: mi collego a 8.8.8.8
```

Il controllo sul nome approva tutto, compreso l'indirizzo delle credenziali del cloud. Quello
sull'indirizzo funziona, ma le ultime due righe mostrano che non basta *che cosa* si controlla: conta
*quando*. Con due risoluzioni il programma approva `8.8.8.8` e si collega a `10.0.0.5`.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non bloccare queste connessioni con il firewall del server?</summary>
<p>Conviene farlo, come seconda difesa. Da solo però non distingue chi chiede: il Control Plane ha buoni
motivi per raggiungere il proprio database su un indirizzo privato, e il firewall vede la stessa macchina
in entrambi i casi. Solo il programma sa che quella connessione nasce da un campo scritto da un
cliente.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Le due falle avevano la stessa forma: *qualcuno scrive un indirizzo, qualcun altro ci si collega*. Vale la
pena cercarla nei propri sistemi. Webhook, anteprime dei link, importazioni da URL, avatar da remoto: ogni
volta che un utente fornisce un indirizzo e il server lo usa, la domanda è di chi sia la rete da cui parte
la connessione.

Nel [prossimo capitolo]({{< relref "post/opensase-sni-ech" >}}) si torna sul traffico: come fa l'Edge a sapere quale sito state visitando, se è tutto
cifrato? La mappa completa è nella [pagina della serie]({{< relref "post/opensase-la-serie" >}}).
