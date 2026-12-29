---
title: "Docker e firewall: perché ufw non blocca le porte pubblicate"
description: "Una porta pubblicata con docker run -p resta raggiungibile anche se ufw la nega. Il percorso del pacchetto tra DNAT, INPUT e FORWARD, l'errore tipico in DOCKER-USER e tre difese: bind su localhost, conntrack e una tabella nftables che nega per default."
slug: "docker-published-ports-firewall-bypass"
date: 2026-12-29T09:00:00+02:00
lastmod: 2026-12-29T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Hardening
    - Linux
keywords:
    - Docker
    - ufw
    - DOCKER-USER
    - nftables
    - conntrack
    - DNAT
image: "cover.png"
toc: true
math: false
links:
  - title: "Docker Docs — Packet filtering and firewalls"
    description: "Come Docker usa il firewall dell'host e perché non va d'accordo con ufw."
    website: https://docs.docker.com/engine/network/packet-filtering-firewalls/
  - title: "Docker Docs — Docker with iptables"
    description: "La catena DOCKER-USER e il filtro sull'indirizzo e la porta originali."
    website: https://docs.docker.com/engine/network/firewall-iptables/
  - title: "Docker Docs — Port publishing and mapping"
    description: "Pubblicazione delle porte, bind su localhost e indirizzo predefinito."
    website: https://docs.docker.com/engine/network/port-publishing/
  - title: "nftables wiki — Configuring chains"
    description: "Hook, priorità e perché un accept non è sempre definitivo."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Configuring_chains
---

## Perché conta

Un server con ufw attivo, tutto negato in ingresso tranne SSH. Avvii un database con
`docker run -p 5432:5432` per collegarti dalla stessa macchina, e pensi che il firewall lo protegga.
Invece il database è raggiungibile da tutta la rete, e se il server ha un IP pubblico, da Internet.

Non è un bug, e la documentazione di Docker lo dice apertamente: pubblicare una porta la apre al mondo
esterno, e il traffico viene deviato prima di arrivare alle regole di ufw. Il guaio è che nulla lo segnala:
`ufw status` continua a mostrare `DENY`. Chi si fida di quell'output ha un servizio esposto e la prova
scritta del contrario.

## Come funziona

Netfilter fa passare i pacchetti per strade diverse. Quelli destinati all'host attraversano l'hook
`input`, quelli da inoltrare altrove l'hook `forward` (le basi sono nell'articolo sui
[firewall stateful]({{< relref "post/stateful-firewalls-nftables" >}})). Il bivio arriva *dopo*
`prerouting`, ed è lì che Docker interviene: una regola di DNAT sostituisce l'indirizzo di destinazione
dell'host con quello del container.

```mermaid
flowchart LR
    P["Pacchetto per<br/>192.0.2.10:8080"] --> D["prerouting<br/>DNAT di Docker"]
    D -->|"ora è per 172.17.0.2:80"| R{"Destinazione<br/>locale?"}
    R -->|"no"| U["forward<br/>DOCKER-USER"]
    U --> F["forward<br/>catene Docker"]
    F --> C["Container"]
    R -->|"sì"| I["input<br/>regole ufw"]
    I --> S["Servizio sull'host"]
```

Dopo il DNAT il pacchetto non è più per l'host, quindi viene inoltrato. Le regole scritte con
`ufw allow` e `ufw deny` stanno in `input` e non lo vedono mai. Anche in `forward` Docker mette le sue
catene davanti a quelle di ufw. Per questo la politica `deny (routed)` non aiuta: quando toccherebbe a
lei, il pacchetto è già stato accettato.

## Il problema dal vivo

Ho provato con Docker 29.10 e ufw 0.36, in namespace separati. L'host è `192.0.2.10`, il client esterno
`192.0.2.50`. Sull'host ci sono un container pubblicato sulla porta 8080 e un normale server web sulla
9090:

```console {hl_lines=[7,8]}
# docker run -d --name web -p 8080:80 web
# ufw default deny incoming
# ufw deny 8080/tcp
# ufw --force enable

# dal client esterno
$ curl -m 2 http://192.0.2.10:8080/
ciao dal container, ti vedo da 192.0.2.50:47324
$ curl -m 2 http://192.0.2.10:9090/
curl: (28) Connection timed out
```

ufw blocca il servizio dell'host, ma non il container. Il contatore della regola toglie ogni dubbio:

```console {hl_lines=[3]}
# iptables -vnL ufw-user-input
 pkts bytes target  prot opt in  out  source     destination
    0     0 DROP    6    --  *   *    0.0.0.0/0  0.0.0.0/0    tcp dpt:8080
```

Zero pacchetti. La regola è corretta, ma sta sulla strada sbagliata. La causa è una riga della tabella
`nat`:

```console
# iptables -t nat -S DOCKER
-A DOCKER ! -i docker0 -p tcp -m tcp --dport 8080 -j DNAT --to-destination 172.17.0.2:80
```

**La correzione che non corregge.** Docker offre la catena `DOCKER-USER`, valutata prima delle sue. La
prima idea è scriverci `-p tcp --dport 8080 -j DROP`. Provata: il container risponde ancora e il contatore
resta a zero. In `forward` il DNAT è già avvenuto, e la porta di destinazione è diventata 80.

## La difesa

**1. Non pubblicare ciò che non serve.** Due container sulla stessa rete Docker definita dall'utente si
parlano per nome, senza `-p`. Se la porta serve solo all'host, o a un reverse proxy che gira lì, legala a
localhost:

```bash
docker run -d --name web -p 127.0.0.1:8080:80 web
```

Dal client esterno la connessione scade, dall'host funziona. Con le versioni precedenti alla 28.0.0 non
bastava: la documentazione avverte che gli host dello stesso segmento di rete potevano raggiungere anche
le porte pubblicate su localhost.

**2. Cambiare il valore predefinito.** Così un `-p 8080:80` scritto in fretta non espone nulla. In
`/etc/docker/daemon.json`:

```json {hl_lines=[2,4]}
{
  "ip": "127.0.0.1",
  "default-network-opts": {
    "bridge": { "com.docker.network.bridge.host_binding_ipv4": "127.0.0.1" }
  }
}
```

Servono entrambe: `ip` vale per il bridge predefinito, la seconda per le reti create dopo il riavvio del
demone, comprese quelle di Compose. Le reti già esistenti non cambiano e i servizi Swarm ignorano
l'impostazione. È un default, non un divieto: `-p 0.0.0.0:8082:80` apre comunque la porta.

**3. Filtrare sulla porta originale.** Il connection tracking ricorda la destinazione di partenza, e
`DOCKER-USER` può usarla:

```bash {hl_lines=[2]}
iptables -I DOCKER-USER -i eth0 -p tcp \
  -m conntrack --ctorigdstport 8080 --ctdir ORIGINAL -j DROP
```

Stavolta il contatore sale e il client resta fuori. Le regole aggiunte così, però, spariscono al riavvio
della macchina, e una regola per ogni porta da chiudere è una lista che qualcuno dimenticherà di
aggiornare.

**4. Negare per default con nftables.** Meglio il contrario: tutte le porte pubblicate sono chiuse, tranne
quelle elencate. Una tabella propria non tocca quelle di Docker:

```nft {hl_lines=[14,15,16]}
table inet pubblicate {
    set aperte {
        type inet_service
        elements = { 443 }
    }
    set admin {
        type ipv4_addr
        flags interval
        elements = { 192.0.2.50 }
    }
    chain forward {
        type filter hook forward priority filter - 10; policy accept;
        iifname != "eth0" accept
        ct status dnat ct original proto-dst @aperte accept
        ct status dnat ct original proto-dst 8080 ip saddr @admin accept
        ct status dnat counter log prefix "porta-docker " drop
    }
}
```

Nell'ordine: porte per tutti, porta 8080 solo per gli amministratori, il resto scartato e registrato.
`ct status dnat` seleziona le connessioni tradotte, quindi le risposte al traffico avviato dai container non
vengono toccate. Sostituisci `eth0` con la tua interfaccia esterna; se ne hai più d'una, elencale tutte.

Il meccanismo regge grazie a un'asimmetria di nftables: un `drop` è definitivo, mentre un `accept` vale
solo per quella catena e il pacchetto prosegue verso le successive. La tabella può quindi togliere
permessi a Docker, ma non concederne.

Nelle prove `192.0.2.50` entrava e `192.0.2.51` no. Un secondo container pubblicato sulla 8443 è nato già
chiuso. La tabella è sopravvissuta a `ufw reload` e al riavvio di Docker, e ha funzionato anche con
`--firewall-backend nftables`, dove `DOCKER-USER` non esiste.

Per renderla permanente, salvala in un file caricato all'avvio, ma **senza** `flush ruleset`: quel comando,
presente in molti `/etc/nftables.conf` di esempio, cancella anche le regole di Docker.

**5. Verificare da fuori.** Nessun comando sull'host sostituisce una prova dall'esterno. Per l'inventario:

```bash
docker ps --format '{{.Names}}\t{{.Ports}}' | grep -E '0\.0\.0\.0|\[::\]'
```

Ogni riga è una porta pubblicata su tutte le interfacce. Poi conferma con una
[scansione]({{< relref "post/port-scanning-nmap-detection" >}}) da un'altra macchina tua. Se hai un
firewall a monte, come il security group di un cloud provider, usalo: Docker non può modificarlo.

## Lab

Docker non serve: bastano tre namespace e la stessa regola di DNAT. Da root, in una macchina virtuale:

```bash {hl_lines=[12]}
ip netns add fuori; ip netns add host; ip netns add cont
ip link add f0 netns fuori type veth peer name h0 netns host
ip link add c0 netns cont type veth peer name d0 netns host
ip -n fuori addr add 192.0.2.50/24 dev f0; ip -n host addr add 192.0.2.10/24 dev h0
ip -n host addr add 172.17.0.1/16 dev d0; ip -n cont addr add 172.17.0.2/16 dev c0
ip -n fuori link set f0 up; ip -n cont link set c0 up
ip -n host link set h0 up; ip -n host link set d0 up
ip -n cont route add default via 172.17.0.1
ip netns exec host sysctl -qw net.ipv4.ip_forward=1
ip netns exec host nft -f - <<'EOF'
table inet lab {
    chain ingresso { type nat hook prerouting priority dstnat; iifname "h0" tcp dport 8080 dnat ip to 172.17.0.2:80; }
    chain locale   { type filter hook input priority filter; policy drop; counter; }
    chain inoltro  { type filter hook forward priority filter; policy accept; }
}
EOF
ip netns exec cont python3 -c 'from http.server import *; import socketserver
socketserver.TCPServer(("", 80), SimpleHTTPRequestHandler).serve_forever()' &
sleep 1
ip netns exec fuori curl -s -m 2 -o /dev/null -w '%{http_code}\n' http://192.0.2.10:8080/
```

1. L'ultima riga stampa `200`, eppure `locale` scarta tutto. Quanto segna il suo contatore?
2. Aggiungi a `inoltro` la regola `tcp dport 8080 drop`. Che cosa succede? Come va riscritta?
3. Elimina la catena `ingresso` e riprova. Dove finisce ora il pacchetto?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>Zero (<code>ip netns exec host nft list chain inet lab locale</code>): i pacchetti passano da
<code>forward</code>, non da <code>input</code>.</li>
<li>Il client riceve ancora <code>200</code>, perché dopo il DNAT la porta è 80. Funziona
<code>ct original proto-dst 8080 drop</code>. Anche <code>tcp dport 80 drop</code> blocca, ma colpisce la
porta 80 di tutti i container.</li>
<li>Senza DNAT il pacchetto è davvero per l'host: arriva in <code>input</code>, il contatore di
<code>locale</code> sale e la politica lo scarta. È il comportamento che ci si aspettava da ufw.</li>
</ol>
Per pulire: termina il processo Python, poi <code>ip netns del fuori; ip netns del host; ip netns del cont</code>.
</details>
{{< /rawhtml >}}

## Conclusione

ufw e Docker fanno entrambi il loro lavoro, ma su due strade diverse dello stesso kernel. La regola da
ricordare è che un firewall protegge solo il traffico che lo attraversa: prima di fidarti di un `DENY`,
guarda se il contatore si muove. Per la maggior parte dei server bastano due abitudini, pubblicare su
`127.0.0.1` e tenere una tabella che nega per default le porte tradotte. La
[microsegmentazione]({{< relref "post/network-microsegmentation" >}}) tra container è il passo successivo.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
