---
title: "Esaurire la tabella conntrack: quando lo stato del firewall è il bersaglio"
description: "Un firewall stateful ricorda ogni connessione in una tabella di dimensione finita. Riempirla non richiede banda: basta aprire abbastanza flussi. Come funziona nf_conntrack, perché una connessione completata fa più danni di un SYN flood, e tre difese con nftables: limite per sorgente, timeout corti e traffico senza stato."
slug: "conntrack-table-exhaustion"
date: 2026-12-30T09:00:00+02:00
lastmod: 2026-12-30T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Hardening
    - Linux
    - Attacks
keywords:
    - conntrack
    - nf_conntrack
    - table full
    - ct count
    - nftables
    - state exhaustion
image: "cover.png"
toc: true
math: true
links:
  - title: "kernel.org — nf_conntrack sysctl"
    description: "I parametri di conntrack: max, buckets e i timeout per stato TCP e UDP."
    website: https://docs.kernel.org/networking/nf_conntrack-sysctl.html
  - title: "nftables wiki — Meters (ct count)"
    description: "Contare le connessioni per chiave con un set dinamico e negare oltre la soglia."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Meters
  - title: "nftables wiki — Ct timeout"
    description: "Oggetti timeout per imporre a un flusso una scadenza diversa dal default."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Ct_timeout
  - title: "RFC 5382 — NAT Behavioral Requirements for TCP"
    description: "REQ-5: il timeout di una connessione stabilita non deve scendere sotto 2h4m."
    website: https://www.rfc-editor.org/rfc/rfc5382
---

## Perché conta

Un firewall stateful è utile proprio perché ricorda. Per ogni connessione che attraversa Linux,
`nf_conntrack` tiene una voce: indirizzi, porte, stato, scadenza. È ciò che permette alla regola
`ct state established,related accept` di far rientrare le risposte senza aprire una porta a mano (le basi
sono nell'articolo sui [firewall stateful]({{< relref "post/stateful-firewalls-nftables" >}})).

Quella memoria ha un fondo. La tabella ha una dimensione massima, e quando è piena il kernel scarta i
pacchetti di ogni connessione nuova e scrive `nf_conntrack: table full, dropping packet`. A quel punto il
firewall non blocca più per policy: blocca perché ha finito la memoria di lavoro, e scarta il traffico
legittimo insieme a quello dell'attaccante. Non serve saturare la banda: serve solo aprire abbastanza
flussi. È un denial of service sullo *stato*, non sul collegamento.

## Come funziona

Ogni pacchetto passa dal conntrack prima delle regole di filtro. Se appartiene a un flusso noto aggiorna
la voce; se è nuovo, ne crea una — a meno che la tabella sia piena.

```mermaid
flowchart TD
    P["Pacchetto"] --> L{"Flusso<br/>già in tabella?"}
    L -->|"sì"| U["Aggiorna stato<br/>e scadenza"] --> OK["Alle regole di filtro"]
    L -->|"no"| F{"count &lt; max?"}
    F -->|"sì"| N["Nuova voce"] --> OK
    F -->|"no"| E{"early_drop:<br/>c'è una voce<br/>non ASSURED?"}
    E -->|"sì"| V["Sfratta quella voce<br/>crea la nuova"] --> OK
    E -->|"no"| D["table full<br/>scarta il pacchetto"]
```

La capacità è `nf_conntrack_max`; il valore predefinito segue `nf_conntrack_buckets`, dimensionato sulla
RAM (mai meno di 1024, mai più di 262144 voci di default). Ogni stato ha un suo timeout: un established
TCP resta per default $5$ giorni, un `SYN_RECV` circa $60$ s, un flusso UDP $30$ s.

Il tempo è ciò che rende possibile l'attacco. Se apro flussi al ritmo $r$ e ognuno occupa la tabella per
$t$ secondi prima di scadere, a regime ne tengo aperti

$$N \approx r \cdot t.$$

La tabella si riempie quando $N \ge \text{max}$, cioè con un ritmo

$$r \ge \frac{\text{max}}{t}.$$

Con `max` $=262144$ e flussi che durano $t=120$ s basta $r \approx 2185$ nuovi flussi al secondo: nessuna
banda degna di nota. Allungare $t$, come fa un established TCP a 5 giorni, abbassa ancora la soglia.

## L'attacco

Ho provato in tre namespace (`fuori`, `fw`, `srv`), con `fw` che inoltra verso un web server su
`198.51.100.10:80`. Per rendere l'effetto visibile in pochi secondi ho abbassato il limite a 1024 voci:

```bash {hl_lines=[2]}
echo 1024 > /sys/module/nf_conntrack/parameters/hashsize
sysctl -w net.netfilter.nf_conntrack_max=1024
```

**Tentativo 1: SYN flood con sorgenti finte.** L'approccio ovvio è un diluvio di SYN da indirizzi casuali.

```console {hl_lines=[5]}
# dal namespace esterno
$ hping3 -q -S -p 80 --rand-source -i u500 198.51.100.10
# sul firewall, durante il flood
# conntrack -L | awk '{print $4}' | sort | uniq -c
   1003 SYN_RECV
      1 ESTABLISHED
     20 TIME_WAIT
# conntrack -S | grep -o 'early_drop=[0-9]*'
early_drop=8695
```

La tabella si riempie di `SYN_RECV`, ma — sorpresa — le connessioni legittime continuano a passare,
20 su 20. Il motivo è nella voce `early_drop` del diagramma: quando la tabella è piena, prima di scartare
il kernel cerca una voce **non ASSURED** da sfrattare. Una connessione a metà handshake non è mai ASSURED,
quindi i `SYN_RECV` dell'attaccante vengono sacrificati uno dopo l'altro per fare posto. Contro conntrack,
un SYN flood è rumoroso ma poco efficace; per il backlog del server è un altro discorso, trattato in
[SYN flood e SYN cookies]({{< relref "post/syn-flood-syn-cookies" >}}).

**Tentativo 2: completare l'handshake.** Il flag ASSURED viene messo quando il flusso ha visto traffico in
entrambe le direzioni dopo l'handshake. Una connessione completata e tenuta aperta è quindi *inattaccabile*
da `early_drop`:

```console {hl_lines=[6]}
# una sola sorgente apre 1030 connessioni e le tiene
$ python3 riempi.py 192.0.2.66 1030 20
1024 connessioni aperte
# sul firewall
# conntrack -L | awk '{print $4}' | sort | uniq -c
   1024 ESTABLISHED
# dmesg | tail -1
nf_conntrack: nf_conntrack: table full in netns ..., dropping packet
# un client legittimo, ora
$ python3 prova.py
nuove riuscite 0 / 20
```

Mille connessioni, tutte ASSURED, da una macchina sola: la tabella è piena di voci che `early_drop` non
può toccare, e ogni connessione nuova muore. Il servizio è irraggiungibile e `hping3` non è nemmeno
servito. La lezione è controintuitiva: **chi completa l'handshake fa più danni di chi inonda di SYN**,
perché compra voci che il kernel difende.

## La difesa

Nessun singolo parametro basta. Servono tre idee insieme: dare più spazio, tenere ogni sorgente al suo
posto e non sprecare voci per ciò che non ne ha bisogno.

**1. Dimensionare la tabella e accorciare i timeout.** Alzare `max` da solo sposta solo il problema, ma
una tabella sottodimensionata è un autogol. Insieme, abbassare la permanenza riduce il numeratore $t$ della
formula di prima. In `/etc/sysctl.d/`:

```ini {hl_lines=[3]}
net.netfilter.nf_conntrack_max = 262144
net.netfilter.nf_conntrack_buckets = 262144
net.netfilter.nf_conntrack_tcp_timeout_established = 7440
```

I 5 giorni di default per l'established sono pensati per connessioni idle di lunga durata; `7440` secondi
sono 2 ore e 4 minuti, il minimo che RFC 5382 (REQ-5) impone a un NAT per non tagliare sessioni ancora
vive. È il pavimento, non scendere oltre per l'established; gli stati transitori possono invece essere
molto più corti.

**2. Un limite per sorgente.** Il cuore della difesa: nessun singolo indirizzo deve poter occupare la
tabella. `ct count` conta le connessioni esistenti per una chiave dinamica, e `over` nega oltre la soglia.

```nft {hl_lines=[8,14,15,16]}
table inet filtro {
    ct timeout web {
        protocol tcp
        l3proto ip
        policy = { established : 7440, close_wait : 30, time_wait : 30 }
    }
    set per_sorgente {
        type ipv4_addr
        size 65535
        flags dynamic
    }
    chain inoltro {
        type filter hook forward priority filter; policy drop;
        ct state established,related accept
        ct state invalid drop
        iifname "wan" ip daddr 198.51.100.10 tcp dport 80 ct state new jump nuove_web
    }
    chain nuove_web {
        add @per_sorgente { ip saddr ct count over 100 } counter drop
        ct timeout set "web"
        accept
    }
}
```

La regola `add @per_sorgente { ip saddr ct count over 100 }` crea (o aggiorna) la voce della sorgente e
scarta la connessione nuova se quella sorgente ne ha già 100 attive. Le connessioni di una sola macchina si
fermano a cento, le altre sorgenti non se ne accorgono. Nelle prove un attaccante da `192.0.2.66` restava
inchiodato a quota 100 mentre un client da `192.0.2.50` passava 20 su 20. L'oggetto `ct timeout set "web"`
applica a queste connessioni il timeout accorciato del punto 1. Due avvertenze da campo: `ct count` vuole
`add @set`, non `update`, e il set **non** deve avere un `timeout:` proprio, altrimenti nftables risponde
`Operation not supported`.

**3. Non tracciare ciò che non ha stato.** Un resolver DNS autoritativo vede una query e una risposta per
flusso: tenerne lo stato è spreco puro, e con abbastanza query diventa un vettore di esaurimento. Lo si
esenta da conntrack con `notrack` in una catena a priorità `raw`, prima del tracciamento:

```nft {hl_lines=[4,5]}
table inet senza_stato {
    chain prima {
        type filter hook prerouting priority raw; policy accept;
        iifname "wan" ip daddr 198.51.100.10 udp dport 53 notrack
        iifname "lan" ip saddr 198.51.100.10 udp sport 53 notrack
    }
}
```

Nel filtro, il traffico esentato si riconosce con `ct state untracked accept`. Nelle prove 300 query DNS
non hanno aggiunto una sola voce alla tabella. Con un DNS sotto carico, `notrack` è spesso la differenza tra
una tabella tranquilla e una che trabocca.

**4. Guardare il contatore.** La spia è un sysctl:

```bash
watch -n1 'cat /proc/sys/net/netfilter/nf_conntrack_count; \
  conntrack -S | grep -o "early_drop=[0-9]*\|insert_failed=[0-9]*" | paste -sd" "'
```

`count` vicino a `max`, `early_drop` o `insert_failed` che salgono: la tabella è sotto pressione. Un alert
quando `count` supera l'80 % di `max` arriva prima del primo pacchetto scartato. In uno Zero Trust questa
soglia per sorgente va sul choke point, non sul singolo host; vale lo stesso principio della
[microsegmentazione]({{< relref "post/network-microsegmentation" >}}): nessun peer dovrebbe poter
degradare gli altri.

## Lab

Tre namespace, il limite abbassato per vedere tutto in pochi secondi. Da root, in una VM:

```bash {hl_lines=[11,12]}
ip netns add fuori; ip netns add fw; ip netns add srv
ip link add f0 netns fuori type veth peer name w0 netns fw
ip link add s0 netns srv type veth peer name l0 netns fw
ip -n fuori addr add 192.0.2.66/24 dev f0; ip -n fuori addr add 192.0.2.50/24 dev f0
ip -n fw addr add 192.0.2.1/24 dev w0; ip -n fw addr add 198.51.100.1/24 dev l0
ip -n srv addr add 198.51.100.10/24 dev s0
for x in "fuori f0" "fw w0" "fw l0" "srv s0"; do set -- $x; ip -n $1 link set $2 up; done
ip -n fuori route add default via 192.0.2.1; ip -n srv route add default via 198.51.100.1
ip netns exec fw sysctl -qw net.ipv4.ip_forward=1
echo 1024 > /sys/module/nf_conntrack/parameters/hashsize
ip netns exec fw sysctl -qw net.netfilter.nf_conntrack_max=1024
ip netns exec fw nft -f - <<'EOF'
table inet filtro {
    chain inoltro {
        type filter hook forward priority filter; policy drop;
        ct state established,related accept
        iifname "w0" tcp dport 80 ct state new accept
    }
}
EOF
ip netns exec srv python3 -c 'import socket
s=socket.create_server(("",80),backlog=4096); c=[]
while True: c.append(s.accept())' &
```

`riempi.py` apre N connessioni da un indirizzo e le tiene per qualche secondo:

```python
import socket, sys, time
aperte = []
for _ in range(int(sys.argv[2])):
    s = socket.socket(); s.settimeout(0.2); s.bind((sys.argv[1], 0))
    try: s.connect(("198.51.100.10", 80)); aperte.append(s)
    except OSError: s.close()
print(len(aperte), "connessioni aperte")
time.sleep(int(sys.argv[3]))
```

1. Lancia `ip netns exec fuori python3 riempi.py 192.0.2.66 1030 20`. Mentre gira, da un'altra shell
   `ip netns exec fuori python3 riempi.py 192.0.2.50 10 0`: quante delle 10 nuove riescono? Che cosa dice
   `ip netns exec fw dmesg | tail`?
2. Carica la difesa del punto 2 (adattando `wan`→`w0`) e ripeti. Che cosa cambia per `192.0.2.66` e per
   `192.0.2.50`?
3. Perché un `hping3 -S --rand-source` verso la 80 **non** blocca i client legittimi, mentre le
   connessioni complete sì?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>Zero su 10. <code>192.0.2.66</code> riempie la tabella di voci ESTABLISHED/ASSURED, il contatore tocca
1024 e <code>dmesg</code> stampa <code>nf_conntrack: table full ... dropping packet</code>. Le voci ASSURED
non sono sfrattabili, quindi nulla fa spazio alle nuove.</li>
<li><code>192.0.2.66</code> si ferma a ~100 connessioni (<code>ct count over 100</code> scarta il resto) e
la tabella resta lontana dal limite; <code>192.0.2.50</code> passa tutte e 10. Il limite è per sorgente, non
globale.</li>
<li>Perché i <code>SYN_RECV</code> non sono ASSURED: quando la tabella è piena, <code>early_drop</code> ne
sfratta uno per ogni connessione nuova, così i client legittimi entrano comunque. Completare l'handshake
rende la voce ASSURED e la sottrae a <code>early_drop</code>: è la differenza tra riempire la tabella e
intasarla davvero.</li>
</ol>
Per pulire: <code>pkill -f riempi.py</code>, poi
<code>ip netns del fuori; ip netns del fw; ip netns del srv</code>.
</details>
{{< /rawhtml >}}

## Conclusione

Lo stato che rende comodo un firewall è anche una risorsa finita, e ogni risorsa finita è un bersaglio.
La regola da portare a casa è che contro conntrack conta il numero di flussi, non i byte: chi completa
l'handshake e resta attaccato fa più danni di chi urla SYN, perché compra voci che il kernel difende. Le
difese si sommano — tabella dimensionata, timeout onesti, un tetto per sorgente, `notrack` per ciò che non
ha stato — e nessuna da sola basta. Prima di fidarti di un firewall stateful, guarda `nf_conntrack_count`:
il giorno in cui tocca `max`, il firewall smette di decidere e comincia solo a scartare.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
