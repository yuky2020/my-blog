---
title: "Kill switch: i secondi in cui il tunnel non c'è"
description: "Una VPN che cade non avvisa: il traffico esce in chiaro. Come OpenSASE lo blocca con nftables e WFP, il buco trovato durante gli aggiornamenti e la scelta scomoda su Windows."
slug: "opensase-kill-switch"
date: 2026-12-23T13:17:00+01:00
lastmod: 2026-12-23T13:17:00+01:00
categories:
    - Networking
    - Security
tags:
    - OpenSASE
    - VPN
    - nftables
    - Linux
keywords:
    - kill switch VPN
    - nftables kill switch
    - Windows Filtering Platform
    - VPN leak
    - fail closed
image: "cover.png"
toc: true
links:
  - title: "Il kill switch per Linux"
    description: "La tabella nftables generata dal client."
    website: https://github.com/yuky2020/opensase/blob/main/internal/clientnet/killswitch_linux.go
  - title: "La sostituzione senza buchi"
    description: "Il file reapply.go, con tutti i casi di errore."
    website: https://github.com/yuky2020/opensase/blob/main/internal/clientnet/reapply.go
  - title: "ADR-0054 di OpenSASE"
    description: "Le reti locali fuori dal tunnel e cosa succede quando cambiano."
    website: https://yuky2020.github.io/opensase/adr/0054-local-networks-outside-the-tunnel/
---

## Il problema: una rotta che sparisce

Una VPN dirige il traffico con le rotte. Quella originale del Wi-Fi resta al suo posto, e il client ne
aggiunge due più specifiche che coprono tutta Internet: `0.0.0.0/1` e `128.0.0.0/1`. Vince la più
specifica, quindi tutto entra nel tunnel.

È elegante, perché per tornare alla normalità basta toglierle. Ed è anche il difetto. Se
l'interfaccia del tunnel sparisce, le sue rotte spariscono con lei, e il sistema operativo fa il suo
dovere: usa la rotta rimasta. Il traffico esce in chiaro dal Wi-Fi dell'albergo e nessuno se ne accorge,
perché *tutto continua a funzionare*.

Le rotte dicono da che parte andare. Non sanno dire "da nessun'altra parte". Per quello serve un firewall.

## La regola, vista da vicino

Su Linux OpenSASE crea una tabella [nftables]({{< relref "post/firewall-nftables" >}}) tutta sua. Ridotta
all'osso:

```text
chain output {
    type filter hook output priority 0; policy drop;
    oifname "lo" accept
    oifname "osase0" accept            # il tunnel
    ip daddr { 198.51.100.7 } accept   # Edge e Control Plane
    udp sport 68 udp dport 67 accept   # DHCP
    reject
}
```

Tutto quello che non è elencato non esce. Le eccezioni sono poche, e ognuna ha un motivo:

- **Edge e Control Plane.** Senza, il tunnel non potrebbe nemmeno riaprirsi.
- **DHCP e, su IPv6, la scoperta dei vicini.** Senza, il computer perderebbe la rete.
- **Le reti locali**, se il tenant lo permette. All'inizio erano bloccate, e un utente collegato non
  raggiungeva più la propria stampante. L'unico rimedio era spegnere il kill switch, cioè rinunciare a
  tutta la protezione per un foglio di carta.

L'ultima riga è `reject` e non `drop`. Il programma riceve subito un errore, invece di aspettare a vuoto.

Su Windows il lavoro equivalente lo fa la Windows Filtering Platform, con filtri che hanno un peso:
prima i permessi, in fondo un blocco totale.

## Il DNS è un caso a parte

Aprire le reti locali riapre una porta. Il router di casa è nella rete locale, e di solito è anche un
server DNS: ogni nome chiesto a lui racconta dove state andando.

Perciò il blocco sulla porta 53 viene **prima** del permesso alle reti locali. I nomi passano dal tunnel
anche quando il resto della rete di casa è raggiungibile. Fanno eccezione i nomi come `nas.lan`, che solo
il router conosce: può chiederglieli soltanto il servizio DNS del sistema, riconosciuto dal suo utente, e
non un programma qualsiasi.

## Il bug: il buco durante gli aggiornamenti

Le regole non sono fisse. L'amministratore cambia le reti locali ammesse, il client riceve la nuova
configurazione e la applica senza chiudere il tunnel. Il codice faceva la cosa ovvia:

1. togli rotte e kill switch vecchi;
2. installa quelli nuovi.

Tra il primo passo e il secondo non bloccava più niente. E se il secondo falliva, il buco non era più di
un istante.

La sostituzione della singola tabella era già atomica: nftables accetta "cancella e ricrea" in un'unica
transazione. Ma qui si smontava tutto insieme, rotte comprese, e l'atomicità di un pezzo non rende atomico
l'insieme.

La correzione sfrutta una proprietà di nftables: se due tabelle controllano lo stesso punto, un pacchetto
deve superarle **entrambe**. Un permesso nella prima non annulla il blocco della seconda.

```mermaid
sequenceDiagram
    participant A as Tabella principale
    participant B as Copia
    Note over A: blocca
    A->>B: 1. installa una copia
    Note over A,B: bloccano entrambe
    A->>A: 2. togli la vecchia
    Note over B: blocca la copia
    A->>A: 3. installa la nuova
    Note over A,B: bloccano entrambe
    A->>B: 4. togli la copia
    Note over A: blocca
```

Su Windows il principio è lo stesso, con una seconda sessione di filtri.

Restava da decidere cosa fare quando la nuova configurazione non si installa. Il client rimette la
vecchia. Se non riesce nemmeno quella, chiude il tunnel e **lascia la copia al suo posto**: il computer
resta senza rete finché l'utente non si ricollega o si scollega. È scomodo, ma l'alternativa era proprio
la perdita che il kill switch deve impedire.

La correzione è nella versione 1.1.0. Il test che la protegge esamina ogni singolo passaggio e fallisce se
in un momento qualsiasi non c'è almeno una tabella che blocca.

## Quando muore il programma che protegge

E se si blocca il client stesso? Qui Linux e Windows si comportano in modo opposto.

| | Linux | Windows |
|---|---|---|
| Regole | tabella nel kernel | sessione dinamica legata al processo |
| Il servizio va in crash | il blocco **resta** | il blocco **sparisce** |
| Conseguenza | niente rete, nessuna perdita | rete attiva, possibile perdita fino al riavvio del servizio |
| Come se ne esce | `opensase disconnect` o riavvio | il servizio riparte dopo 5 secondi |

Su Windows esisteva l'opzione più severa: filtri persistenti, che sopravvivono al processo. È stata
scartata per la 1.0, con un motivo pratico: se il servizio si rompe e non riparte, il computer resta
isolato, e chi lo usa non può nemmeno scaricare la correzione.

Non è una scelta gratuita. Il modello delle minacce del progetto segna questo rischio come mitigato solo
in parte, e lascia aperta la domanda su quale comportamento sia giusto. Non c'è una risposta valida per
tutti: dipende da cosa costa di più, un computer isolato o qualche secondo di traffico in chiaro.

## Che cosa non copre

- **Il tempo prima della connessione.** Le regole esistono finché il tunnel è voluto. Un computer appena
  acceso, prima che il client si colleghi, è un computer normale.
- **Le reti locali ammesse.** Quel traffico non passa dall'Edge: nessuno lo ispeziona e nessuno lo
  registra. Chi non lo accetta può imporre il tunnel completo.
- **Un amministratore locale.** Chi ha i privilegi per scrivere una regola del firewall può anche
  toglierla.
- **Android.** Lì il blocco è compito del sistema: "VPN sempre attiva" con "Blocca connessioni senza VPN".

## Lab

Si può provare senza rischiare la propria connessione. Lo script crea una rete isolata, con una finta
scheda Wi-Fi e un finto tunnel. Servono `nft`, `ip` e Python, non i privilegi di root. Salvate come
`killswitch.sh`:

```bash
#!/bin/bash
# Tutto dentro una rete isolata: il firewall del computer non viene toccato.
if [ "$1" != dentro ]; then exec unshare -rn bash "$0" dentro; fi
ip link add fisica type dummy; ip addr add 192.0.2.10/24 dev fisica; ip link set fisica up
ip link add tun0 type dummy;   ip addr add 100.64.0.2/32 dev tun0;   ip link set tun0 up
ip route add default via 192.0.2.1 dev fisica

manda() { # indirizzo -> esce o no?
  python3 - "$1" <<'PY'
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try: s.sendto(b"ciao", (sys.argv[1], 9999)); print("  passa   ", sys.argv[1])
except OSError as e: print("  bloccato", sys.argv[1], "-", e.strerror)
PY
}
tabella() { # nome della tabella
  echo "table inet $1 {}
delete table inet $1
table inet $1 {
  chain output {
    type filter hook output priority 0; policy drop;
    oifname { lo, tun0 } accept
    ip daddr 198.51.100.7 accept   # l'Edge
    reject
  }
}"
}
echo "1. tunnel su, nessun kill switch"
ip route add 0.0.0.0/1 dev tun0; ip route add 128.0.0.0/1 dev tun0; manda 203.0.113.5
echo "2. il tunnel cade"; ip link set tun0 down; manda 203.0.113.5
echo "3. stessa caduta, kill switch attivo"; tabella ks | nft -f -; manda 203.0.113.5; manda 198.51.100.7
echo "4. si toglie la tabella per cambiarla"; nft delete table inet ks; manda 203.0.113.5
echo "5. come sopra, ma con una seconda copia"; tabella ks | nft -f -; tabella ks_copia | nft -f -
nft delete table inet ks; manda 203.0.113.5
```

Eseguitelo con `bash killswitch.sh`:

```text
1. tunnel su, nessun kill switch
  passa    203.0.113.5
2. il tunnel cade
  passa    203.0.113.5
3. stessa caduta, kill switch attivo
  bloccato 203.0.113.5 - Operation not permitted
  passa    198.51.100.7
4. si toglie la tabella per cambiarla
  passa    203.0.113.5
5. come sopra, ma con una seconda copia
  bloccato 203.0.113.5 - Operation not permitted
```

Il caso 2 è quello da ricordare: il tunnel è caduto e il pacchetto è **passato**. Nessun errore, nessun
avviso. Il 4 è il bug, il 5 la correzione: la tabella principale non c'è più, ma la copia blocca ancora.

"Passa" qui vuol dire che il kernel ha accettato di spedire il pacchetto. La scheda è finta, quindi non
arriva da nessuna parte.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non togliere semplicemente la rotta del Wi-Fi, invece di usare un firewall?</summary>
<p>Perché il tunnel stesso ne ha bisogno per raggiungere l'Edge, e perché la rotta non resta tolta. Al
primo rinnovo DHCP, o al primo cambio di rete, il sistema la rimette. Si finirebbe a rincorrere il gestore
di rete, con una finestra scoperta ogni volta. Il firewall non deve inseguire nessuno: qualunque rotta
compaia, i pacchetti in uscita passano comunque da lui.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un kill switch si giudica nei momenti di passaggio: quando il tunnel cade, quando le regole cambiano,
quando muore il programma che le ha scritte. A regime funzionano tutti.

Vale anche per il vostro firewall. Se lo aggiornate con uno script che prima svuota e poi ricarica, tra i
due comandi c'è lo stesso buco.

Finora abbiamo protetto chi si collega. Nel [prossimo capitolo]({{< relref "post/opensase-connector-ztna" >}}) si passa dall'altra parte: un'applicazione
interna da pubblicare senza aprire nemmeno una porta. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
