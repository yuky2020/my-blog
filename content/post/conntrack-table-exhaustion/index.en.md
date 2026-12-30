---
title: "Exhausting the conntrack table: when the firewall's state is the target"
description: "A stateful firewall remembers every connection in a table of finite size. Filling it takes no bandwidth: just open enough flows. How nf_conntrack works, why a completed connection does more harm than a SYN flood, and three nftables defenses: a per-source cap, short timeouts and stateless traffic."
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
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "kernel.org — nf_conntrack sysctl"
    description: "The conntrack parameters: max, buckets and the timeouts for each TCP and UDP state."
    website: https://docs.kernel.org/networking/nf_conntrack-sysctl.html
  - title: "nftables wiki — Meters (ct count)"
    description: "Count connections per key with a dynamic set and deny past the threshold."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Meters
  - title: "nftables wiki — Ct timeout"
    description: "Timeout objects to give a flow an expiry different from the default."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Ct_timeout
  - title: "RFC 5382 — NAT Behavioral Requirements for TCP"
    description: "REQ-5: an established connection's idle timeout must not drop below 2h4m."
    website: https://www.rfc-editor.org/rfc/rfc5382
---

## Why it matters

A stateful firewall is useful precisely because it remembers. For every connection that crosses Linux,
`nf_conntrack` keeps an entry: addresses, ports, state, expiry. That is what lets the rule
`ct state established,related accept` let replies back in without opening a port by hand (the basics are in
the article on [stateful firewalls]({{< relref "post/stateful-firewalls-nftables" >}})).

That memory has a floor. The table has a maximum size, and when it is full the kernel drops the packets of
every new connection and logs `nf_conntrack: table full, dropping packet`. At that point the firewall no
longer blocks by policy: it blocks because it has run out of working memory, and it drops legitimate traffic
along with the attacker's. You do not need to saturate the link: you only need to open enough flows. It is a
denial of service on *state*, not on the link.

## How it works

Every packet passes through conntrack before the filter rules. If it belongs to a known flow it updates the
entry; if it is new, it creates one — unless the table is full.

```mermaid
flowchart TD
    P["Packet"] --> L{"Flow<br/>already in table?"}
    L -->|"yes"| U["Update state<br/>and expiry"] --> OK["To the filter rules"]
    L -->|"no"| F{"count &lt; max?"}
    F -->|"yes"| N["New entry"] --> OK
    F -->|"no"| E{"early_drop:<br/>is there a<br/>non-ASSURED entry?"}
    E -->|"yes"| V["Evict that entry,<br/>create the new one"] --> OK
    E -->|"no"| D["table full,<br/>drop the packet"]
```

The capacity is `nf_conntrack_max`; the default follows `nf_conntrack_buckets`, sized from RAM (never fewer
than 1024, never more than 262144 entries by default). Each state has its own timeout: an established TCP
entry stays for $5$ days by default, a `SYN_RECV` about $60$ s, a UDP flow $30$ s.

Time is what makes the attack possible. If I open flows at rate $r$ and each one occupies the table for
$t$ seconds before expiring, at steady state I hold

$$N \approx r \cdot t.$$

The table fills when $N \ge \text{max}$, that is, at a rate of

$$r \ge \frac{\text{max}}{t}.$$

With `max` $=262144$ and flows that last $t=120$ s, $r \approx 2185$ new flows per second is enough: no
bandwidth worth mentioning. Stretching $t$, as a 5-day established TCP entry does, lowers the bar further.

## The attack

I tested this in three namespaces (`fuori`/outside, `fw`, `srv`), with `fw` forwarding to a web server on
`198.51.100.10:80`. To make the effect visible in seconds I lowered the limit to 1024 entries:

```bash {hl_lines=[2]}
echo 1024 > /sys/module/nf_conntrack/parameters/hashsize
sysctl -w net.netfilter.nf_conntrack_max=1024
```

**Attempt 1: a SYN flood with spoofed sources.** The obvious approach is a deluge of SYNs from random
addresses.

```console {hl_lines=[5]}
# from the external namespace
$ hping3 -q -S -p 80 --rand-source -i u500 198.51.100.10
# on the firewall, during the flood
# conntrack -L | awk '{print $4}' | sort | uniq -c
   1003 SYN_RECV
      1 ESTABLISHED
     20 TIME_WAIT
# conntrack -S | grep -o 'early_drop=[0-9]*'
early_drop=8695
```

The table fills with `SYN_RECV`, but — a surprise — legitimate connections keep getting through, 20 out of
20. The reason is in the `early_drop` box of the diagram: when the table is full, before dropping, the
kernel looks for a **non-ASSURED** entry to evict. A half-handshake connection is never ASSURED, so the
attacker's `SYN_RECV` entries are sacrificed one after another to make room. Against conntrack a SYN flood
is noisy but ineffective; for the server's backlog it is another story, covered in
[SYN flood and SYN cookies]({{< relref "post/syn-flood-syn-cookies" >}}).

**Attempt 2: complete the handshake.** The ASSURED flag is set once the flow has seen traffic in both
directions after the handshake. A completed, held-open connection is therefore *immune* to `early_drop`:

```console {hl_lines=[6]}
# a single source opens 1030 connections and holds them
$ python3 riempi.py 192.0.2.66 1030 20
1024 connessioni aperte
# on the firewall
# conntrack -L | awk '{print $4}' | sort | uniq -c
   1024 ESTABLISHED
# dmesg | tail -1
nf_conntrack: nf_conntrack: table full in netns ..., dropping packet
# a legitimate client, now
$ python3 prova.py
nuove riuscite 0 / 20
```

A thousand connections, all ASSURED, from one machine: the table is full of entries `early_drop` cannot
touch, and every new connection dies. The service is unreachable and `hping3` was not even needed. The
lesson is counterintuitive: **whoever completes the handshake does more damage than whoever floods SYNs**,
because they buy entries the kernel defends.

## The defense

No single knob is enough. Three ideas together are needed: give it more room, keep each source in its
place, and don't waste entries on what doesn't need them.

**1. Size the table and shorten the timeouts.** Raising `max` alone just moves the problem, but an
undersized table is an own goal. Together, lowering how long an entry lingers shrinks the numerator $t$ of
the earlier formula. In `/etc/sysctl.d/`:

```ini {hl_lines=[3]}
net.netfilter.nf_conntrack_max = 262144
net.netfilter.nf_conntrack_buckets = 262144
net.netfilter.nf_conntrack_tcp_timeout_established = 7440
```

The default 5 days for an established entry is meant for long-lived idle connections; `7440` seconds is
2 hours and 4 minutes, the minimum RFC 5382 (REQ-5) requires of a NAT so it does not cut still-live
sessions. It is the floor; do not go below it for the established state, though the transitory states can be
much shorter.

**2. A per-source cap.** The heart of the defense: no single address should be able to occupy the table.
`ct count` counts the existing connections for a dynamic key, and `over` denies past the threshold.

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

The rule `add @per_sorgente { ip saddr ct count over 100 }` creates (or updates) the source's entry and
drops the new connection if that source already has 100 active. One machine's connections stop at a hundred,
other sources never notice. In my tests an attacker from `192.0.2.66` was pinned at 100 while a client from
`192.0.2.50` got through 20 out of 20. The `ct timeout set "web"` object applies the shortened timeout from
step 1 to these connections. Two field notes: `ct count` wants `add @set`, not `update`, and the set must
**not** have its own `timeout:`, or nftables answers `Operation not supported`.

**3. Don't track what has no state.** An authoritative DNS resolver sees one query and one reply per flow:
keeping state is pure waste, and with enough queries it becomes an exhaustion vector itself. Exempt it from
conntrack with `notrack` in a chain at `raw` priority, before tracking happens:

```nft {hl_lines=[4,5]}
table inet senza_stato {
    chain prima {
        type filter hook prerouting priority raw; policy accept;
        iifname "wan" ip daddr 198.51.100.10 udp dport 53 notrack
        iifname "lan" ip saddr 198.51.100.10 udp sport 53 notrack
    }
}
```

In the filter, exempted traffic is matched with `ct state untracked accept`. In my tests 300 DNS queries
added not a single entry to the table. With a DNS under load, `notrack` is often the difference between a
quiet table and one that overflows.

**4. Watch the counter.** The warning light is a sysctl:

```bash
watch -n1 'cat /proc/sys/net/netfilter/nf_conntrack_count; \
  conntrack -S | grep -o "early_drop=[0-9]*\|insert_failed=[0-9]*" | paste -sd" "'
```

`count` close to `max`, `early_drop` or `insert_failed` climbing: the table is under pressure. An alert when
`count` passes 80% of `max` arrives before the first dropped packet. In a Zero Trust setting this per-source
cap belongs on the choke point, not on the individual host; the same principle as
[microsegmentation]({{< relref "post/network-microsegmentation" >}}) applies: no peer should be able to
degrade the others.

## Lab

Three namespaces, the limit lowered to see everything in seconds. As root, in a VM (`fuori` means
"outside"):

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

`riempi.py` ("fill") opens N connections from one address and holds them for a few seconds:

```python
import socket, sys, time
aperte = []                                    # held
for _ in range(int(sys.argv[2])):
    s = socket.socket(); s.settimeout(0.2); s.bind((sys.argv[1], 0))
    try: s.connect(("198.51.100.10", 80)); aperte.append(s)
    except OSError: s.close()
print(len(aperte), "connessioni aperte")       # connections opened
time.sleep(int(sys.argv[3]))
```

1. Run `ip netns exec fuori python3 riempi.py 192.0.2.66 1030 20`. While it runs, from another shell
   `ip netns exec fuori python3 riempi.py 192.0.2.50 10 0`: how many of the 10 new ones succeed? What does
   `ip netns exec fw dmesg | tail` say?
2. Load the defense from step 2 (adapting `wan`→`w0`) and repeat. What changes for `192.0.2.66` and for
   `192.0.2.50`?
3. Why does `hping3 -S --rand-source` at port 80 **not** block legitimate clients, while complete
   connections do?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>Zero out of 10. <code>192.0.2.66</code> fills the table with ESTABLISHED/ASSURED entries, the counter
hits 1024 and <code>dmesg</code> prints <code>nf_conntrack: table full ... dropping packet</code>. ASSURED
entries can't be evicted, so nothing makes room for the new ones.</li>
<li><code>192.0.2.66</code> stops at ~100 connections (<code>ct count over 100</code> drops the rest) and
the table stays far from the limit; <code>192.0.2.50</code> gets all 10 through. The cap is per source, not
global.</li>
<li>Because <code>SYN_RECV</code> entries are not ASSURED: when the table is full, <code>early_drop</code>
evicts one for each new connection, so legitimate clients get in anyway. Completing the handshake makes the
entry ASSURED and shields it from <code>early_drop</code>: that is the difference between filling the table
and truly clogging it.</li>
</ol>
To clean up: <code>pkill -f riempi.py</code>, then
<code>ip netns del fuori; ip netns del fw; ip netns del srv</code>.
</details>
{{< /rawhtml >}}

## Conclusion

The state that makes a firewall convenient is also a finite resource, and every finite resource is a target.
The takeaway is that against conntrack the number of flows matters, not the bytes: whoever completes the
handshake and stays attached does more harm than whoever shouts SYNs, because they buy entries the kernel
defends. The defenses add up — a sized table, honest timeouts, a cap per source, `notrack` for what has no
state — and none alone is enough. Before you trust a stateful firewall, watch `nf_conntrack_count`: the day
it reaches `max`, the firewall stops deciding and starts only dropping.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
