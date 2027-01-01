---
title: "NAT slipstreaming: quando l'ALG del router apre le porte da solo"
description: "Un ALG (Application Layer Gateway) legge dentro i pacchetti per aiutare protocolli come FTP e SIP ad aprire porte di ritorno. NAT slipstreaming abusa di quella cortesia: una pagina web convince il conntrack helper a bucare il NAT verso un servizio interno. Come funziona l'expectation, perché basta un pacchetto ben confezionato, e la difesa: spegnere l'assegnazione automatica degli helper e legarli solo alle porte giuste."
slug: "nat-slipstreaming-conntrack-alg"
date: 2027-01-01T09:00:00+02:00
lastmod: 2027-01-01T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Attacks
    - Hardening
    - Linux
keywords:
    - NAT slipstreaming
    - ALG
    - conntrack helper
    - nf_conntrack_helper
    - SIP ALG
    - nftables
math: true
toc: true
image: "cover.png"
links:
  - title: "RFC 959 — File Transfer Protocol"
    description: "Il comando PORT: è FTP stesso ad annunciare in chiaro l'indirizzo e la porta del canale dati. È il modello che ogni ALG deve imitare."
    website: https://www.rfc-editor.org/rfc/rfc959
  - title: "RFC 3261 — SIP: Session Initiation Protocol"
    description: "SIP porta dentro il corpo del messaggio (SDP) gli indirizzi dei flussi media. L'ALG SIP riscrive quei campi e apre i pinhole corrispondenti."
    website: https://www.rfc-editor.org/rfc/rfc3261
  - title: "kernel.org — nf_conntrack sysctl"
    description: "nf_conntrack_helper: l'assegnazione automatica degli helper, disattivata per default dal kernel 4.7. È il primo interruttore della difesa."
    website: https://docs.kernel.org/networking/nf_conntrack-sysctl.html
  - title: "netfilter.org — Secure use of iptables and connection tracking helpers"
    description: "Il documento ufficiale di netfilter sul perché l'auto-assegnazione è pericolosa e come legare gli helper a porte esplicite."
    website: https://www.netfilter.org/documentation/HOWTO/netfilter-extensions-HOWTO-3.html
---

## Perché conta

Un NAT dovrebbe essere una strada a senso unico: l'interno raggiunge l'esterno, l'esterno no. Eppure
alcuni protocolli rompono quella regola per necessità. FTP in modalità attiva, SIP, H.323, IRC DCC:
tutti negoziano una **seconda connessione** su una porta decisa al volo, e l'annunciano *dentro* il
payload. Perché quel canale di ritorno attraversi il NAT, il router deve leggere dentro i pacchetti,
capire quale porta sta per servire, e aprire un varco temporaneo verso l'host interno. Quel pezzo di
router si chiama **ALG** — Application Layer Gateway — e su Linux vive nei *conntrack helper*.

NAT slipstreaming, reso famoso da Samy Kamkar nel 2020, ribalta quella cortesia. Una vittima dietro NAT
apre una pagina web ostile. Il browser, con il traffico HTTP di tutti i giorni, viene indotto a emettere
un pacchetto che all'ALG *sembra* l'annuncio di un canale dati FTP o SIP. L'helper ci crede, registra
l'**expectation**, e apre una porta dall'esterno verso un servizio interno che non avrebbe mai dovuto
essere raggiungibile. Nessun exploit del router, nessuna password: l'attaccante usa il NAT esattamente
come è stato progettato per funzionare. È per questo che conta capire l'ALG prima di lasciarlo acceso.

## Come funziona

Il meccanismo chiave è l'*expectation*: una prenotazione che un helper deposita nel conntrack dicendo
"sta per arrivare un flusso correlato su questa tupla, lascialo passare". La regola
`ct state established,related accept` — la stessa dei [firewall stateful]({{< relref "post/stateful-firewalls-nftables" >}}) —
accetta quel flusso come `related`.

```mermaid
sequenceDiagram
    participant V as Vittima (browser)
    participant R as Router / ALG helper
    participant A as Attaccante
    A->>V: pagina web ostile (JS)
    Note over V: il JS forza un pacchetto<br/>che imita un annuncio FTP/SIP
    V->>R: pacchetto "PORT / SDP" verso l'esterno
    Note over R: l'helper legge il payload,<br/>estrae IP:porta, crea un'EXPECTATION
    A->>R: connessione in ingresso sulla porta prenotata
    R->>V: conntrack marca il flusso "related" → pinhole aperto
    Note over V,A: l'attaccante raggiunge un servizio interno
```

Il costo dell'attacco si misura in quanti tentativi servono. Se il canale di ritorno usa una porta tra
quelle effimere $P$ e l'attaccante può indurre $k$ annunci, la probabilità di colpire almeno una porta
utile è

$$p = 1 - \left(1 - \frac{1}{P}\right)^{k}.$$

Ma lo slipstreaming non tira a indovinare: è l'helper stesso a leggere la porta che l'attaccante ha
scritto nel payload. La porta non è casuale, è **scelta**, quindi $k$ collassa a pochi pacchetti e $p$
tende a 1. Il lavoro vero dell'attacco sta tutto nel confezionare un payload che sopravviva a come il
browser lo spezzetta in segmenti TCP e che l'ALG riconosca come valido.

## Il meccanismo

Il cuore è l'helper che fa esattamente il suo mestiere. Prendiamo FTP attivo: il client annuncia il
canale dati con `PORT h1,h2,h3,h4,p1,p2` (RFC 959), dove i sei numeri sono IP e porta in decimale. Con
un ALG acceso, ecco cosa compare nella tabella delle expectation quando quel comando passa:

```console {hl_lines=[6]}
# sul router, mentre un client interno fa FTP attivo
# cat /proc/net/nf_conntrack_expect
297 l3proto = 2 proto = 6 src=0.0.0.0 dst=203.0.113.9 sport=0 dport=54210 ftp
#        ^ timeout   ^ tcp                ^ host interno        ^ porta annunciata dal PORT
# nft list ruleset | grep -A2 'ct helper'
	ct helper ftp-helper {
		type "ftp" protocol tcp
	}
```

Quella riga è il pinhole: per 297 secondi, qualunque connessione verso `203.0.113.9:54210` sarà trattata
come `related` e passerà il firewall. L'helper l'ha creata leggendo un numero dal payload. Lo
slipstreaming consiste nel far scrivere quel numero all'attaccante invece che al client legittimo —
tipicamente inducendo il browser della vittima a inviare, su una connessione che l'ALG sta ispezionando,
byte che formano un `PORT` (o un `INVITE`/SDP per l'helper SIP) con IP e porta a scelta dell'aggressore.

Il punto da portare a casa non è la sintassi di un payload, ma il modello di fiducia: **un ALG crede a
ciò che legge nel traffico e agisce di conseguenza sul firewall.** Se il traffico può essere influenzato
da una pagina remota, il firewall obbedisce a quella pagina.

## La difesa

La buona notizia: questa classe di attacco si chiude alla radice, e la chiusura è già il default sui
kernel moderni. Tre livelli, dal più generale al più specifico.

**1. Niente assegnazione automatica degli helper.** Storicamente, Linux provava ad attaccare un helper a
*qualunque* flusso sulla porta "nota" del protocollo (21 per FTP, 5060 per SIP). È precisamente questo
automatismo che lo slipstreaming sfrutta. Dal kernel 4.7 il default è spento; verificalo e fissalo:

```ini {hl_lines=[2]}
# /etc/sysctl.d/10-conntrack.conf
net.netfilter.nf_conntrack_helper = 0
```

Con questo a `0`, nessun flusso riceve un helper solo perché capita sulla porta giusta. Se non usi FTP
attivo, SIP o IRC attraverso il router, **questo da solo basta**: non servono ALG, e spenti non possono
aprire nulla.

**2. Se un helper serve davvero, legalo a una porta esplicita.** Un centralino SIP interno legittimo ha
bisogno dell'helper. Allora lo si assegna *a mano*, solo al traffico verso quel server e quella porta,
mai in automatico. In nftables (provato con `nft -f` in un network namespace, ruleset che compila pulito):

```nft {hl_lines=[2,3,4,11]}
table inet filtro {
    ct helper sip-helper {
        type "sip" protocol udp
    }
    chain prerouting {
        type filter hook prerouting priority filter; policy accept;
        # SOLO verso il PBX interno, SOLO sulla porta SIP: nient'altro riceve l'helper
        ip daddr 198.51.100.10 udp dport 5060 ct helper set "sip-helper"
    }
    chain forward {
        type filter hook forward priority filter; policy drop;
        ct state established,related accept
        ct state invalid drop
    }
}
```

La riga evidenziata è l'unica porta d'ingresso all'ALG: un flusso verso qualsiasi altro host, o su
qualsiasi altra porta, non viene mai ispezionato e quindi non può generare expectation. Slipstreaming ha
bisogno che l'helper guardi il traffico del browser (porte HTTP, host arbitrari): con l'assegnazione
legata a `198.51.100.10:5060`, quel traffico non è mai candidato.

**3. Tenere il raggio dell'helper al minimo.** Un'expectation creata da un helper FTP non dovrebbe poter
aprire un varco verso una porta privilegiata a scelta dell'attaccante: la porta annunciata va filtrata.
Qui serve ancora nftables, perché il flusso `related` passa comunque dalla catena `forward` e lì lo si
può restringere:

```nft {hl_lines=[4]}
    chain forward {
        type filter hook forward priority filter; policy drop;
        # un canale dati "related" è accettato solo verso porte alte, mai verso 22/80/443…
        ct state related tcp dport >= 1024 accept
        ct state established accept
        ct state invalid drop
    }
```

La regola generale: **un helper deve servire un solo protocollo, su un solo insieme di porte, verso un
solo insieme di host, e aprire solo verso porte non privilegiate.** Tutto ciò che allarga quel raggio
allarga la superficie dello slipstreaming. Vale lo stesso principio della
[microsegmentazione]({{< relref "post/network-microsegmentation" >}}): meno cose un componente è
autorizzato a fare, meno può essere piegato a farne di sbagliate.

## Lab

L'obiettivo del lab è *vedere* un helper creare un'expectation e poi vederlo tacere quando lo si lega a
una porta esplicita. Due namespace, `client` e `gw`, con `gw` che fa da router. Da root, in una VM
(niente traffico reale verso terzi: tutto resta tra i namespace):

```bash {hl_lines=[8,9]}
ip netns add client; ip netns add gw
ip link add c0 netns client type veth peer name g0 netns gw
ip -n client addr add 192.0.2.2/24 dev c0
ip -n gw addr add 192.0.2.1/24 dev g0
ip -n client link set c0 up; ip -n gw link set g0 up
ip -n client route add default via 192.0.2.1
ip netns exec gw sysctl -qw net.ipv4.ip_forward=1
# difesa 1: assegnazione automatica degli helper SPENTA
ip netns exec gw sysctl -qw net.netfilter.nf_conntrack_helper=0
```

`gw` con un helper FTP legato **solo** alla porta 21 verso un finto server `203.0.113.9`:

```bash
ip netns exec gw nft -f - <<'EOF'
table inet filtro {
    ct helper ftp-helper { type "ftp" protocol tcp; }
    chain prerouting {
        type filter hook prerouting priority filter; policy accept;
        ip daddr 203.0.113.9 tcp dport 21 ct helper set "ftp-helper"
    }
}
EOF
```

1. Con `nf_conntrack_helper=0` e nessuna regola `ct helper set`, fai passare un finto comando `PORT`
   verso una porta qualsiasi (es. 8080) e guarda
   `ip netns exec gw cat /proc/net/nf_conntrack_expect`. Quante expectation compaiono?
2. Ora manda lo stesso `PORT` verso `203.0.113.9:21` (la porta legata all'helper). Cosa cambia nella
   tabella delle expectation?
3. Perché legare l'helper a `ip daddr 203.0.113.9 tcp dport 21` rende lo slipstreaming via browser
   inefficace, anche se l'helper FTP è comunque caricato?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>Nessuna. Con l'auto-assegnazione spenta e nessuna regola esplicita, il flusso verso la 8080 non ha
helper: il comando <code>PORT</code> è solo byte in un payload e non crea alcuna expectation. La tabella
resta vuota.</li>
<li>Compare una riga in <code>nf_conntrack_expect</code> con la tupla annunciata dal <code>PORT</code>:
l'helper era attaccato a quel flusso (porta 21 verso quell'host) e ha fatto il suo lavoro, aprendo il
pinhole. È il comportamento legittimo di FTP attivo.</li>
<li>Perché il traffico di un browser va su host e porte arbitrari (HTTP/HTTPS verso il sito
dell'attaccante), mai verso <code>203.0.113.9:21</code>. La regola fa sì che <em>solo</em> quel flusso
riceva l'helper; il traffico del browser non viene mai ispezionato, quindi non può far nascere
expectation scelte dall'attaccante. L'ALG esiste ma non è raggiungibile dall'attacco.</li>
</ol>
Per pulire: <code>ip netns del client; ip netns del gw</code>.
</details>
{{< /rawhtml >}}

## Conclusione

NAT slipstreaming non buca un router: lo convince a fare il suo mestiere per conto dell'attaccante. La
debolezza non è un bug nell'ALG, è il modello di fiducia — *credo a ciò che leggo nel payload e apro il
firewall di conseguenza* — applicato a traffico che una pagina remota può influenzare. La difesa segue
la stessa logica al contrario: non lasciare che l'helper guardi traffico che non dovrebbe. Spegni
l'assegnazione automatica (è già il default, ma verificalo), e se un protocollo ti serve davvero lega il
suo helper a un host e a una porta precisi. Un ALG che ispeziona solo il flusso giusto non ha nulla da
aprire per sbaglio. Il resto del traffico, incluso quello del browser della vittima, torna a essere
quello che il NAT prometteva: una strada a senso unico.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
