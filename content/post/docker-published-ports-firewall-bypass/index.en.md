---
title: "Docker and firewalls: why ufw does not block published ports"
description: "A port published with docker run -p stays reachable even if ufw denies it. The packet path through DNAT, INPUT and FORWARD, the classic DOCKER-USER mistake, and three defenses: binding to localhost, conntrack and a default-deny nftables table."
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
image: "cover-en.jpg"
toc: true
math: false
links:
  - title: "Docker Docs — Packet filtering and firewalls"
    description: "How Docker uses the host firewall and why it does not get along with ufw."
    website: https://docs.docker.com/engine/network/packet-filtering-firewalls/
  - title: "Docker Docs — Docker with iptables"
    description: "The DOCKER-USER chain and filtering on the original address and port."
    website: https://docs.docker.com/engine/network/firewall-iptables/
  - title: "Docker Docs — Port publishing and mapping"
    description: "Publishing ports, binding to localhost and the default address."
    website: https://docs.docker.com/engine/network/port-publishing/
  - title: "nftables wiki — Configuring chains"
    description: "Hooks, priorities and why an accept is not always final."
    website: https://wiki.nftables.org/wiki-nftables/index.php/Configuring_chains
---

## Why it matters

A server with ufw enabled, everything inbound denied except SSH. You start a database with
`docker run -p 5432:5432` to reach it from the same machine, and assume the firewall protects it. Instead
the database is reachable from the whole network and, if the server has a public IP, from the Internet.

This is not a bug, and Docker's documentation says so openly: publishing a port opens it to the outside
world, and the traffic is diverted before it reaches ufw's rules. The trouble is that nothing tells you:
`ufw status` keeps showing `DENY`. Anyone trusting that output has an exposed service and written proof of
the opposite.

## How it works

Netfilter sends packets down different paths. Those addressed to the host go through the `input` hook,
those to be forwarded elsewhere through the `forward` hook (the basics are in the article on
[stateful firewalls]({{< relref "post/stateful-firewalls-nftables" >}})). The fork comes *after*
`prerouting`, and that is where Docker steps in: a DNAT rule replaces the host's destination address with
the container's.

```mermaid
flowchart LR
    P["Packet for<br/>192.0.2.10:8080"] --> D["prerouting<br/>Docker DNAT"]
    D -->|"now for 172.17.0.2:80"| R{"Local<br/>destination?"}
    R -->|"no"| U["forward<br/>DOCKER-USER"]
    U --> F["forward<br/>Docker chains"]
    F --> C["Container"]
    R -->|"yes"| I["input<br/>ufw rules"]
    I --> S["Service on the host"]
```

After DNAT the packet is no longer for the host, so it gets forwarded. Rules written with `ufw allow` and
`ufw deny` live in `input` and never see it. In `forward`, too, Docker puts its chains ahead of ufw's. That
is why the `deny (routed)` policy does not help: by the time its turn comes, the packet has already been
accepted.

## The problem, live

I tested this with Docker 29.10 and ufw 0.36, in separate namespaces. The host is `192.0.2.10`, the
external client `192.0.2.50`. The host runs a container published on port 8080 and an ordinary web server
on 9090 (the container's reply, "ciao dal container, ti vedo da", means "hello from the container, I see
you from"):

```console {hl_lines=[7,8]}
# docker run -d --name web -p 8080:80 web
# ufw default deny incoming
# ufw deny 8080/tcp
# ufw --force enable

# from the external client
$ curl -m 2 http://192.0.2.10:8080/
ciao dal container, ti vedo da 192.0.2.50:47324
$ curl -m 2 http://192.0.2.10:9090/
curl: (28) Connection timed out
```

ufw blocks the host's service, but not the container. The rule's counter removes any doubt:

```console {hl_lines=[3]}
# iptables -vnL ufw-user-input
 pkts bytes target  prot opt in  out  source     destination
    0     0 DROP    6    --  *   *    0.0.0.0/0  0.0.0.0/0    tcp dpt:8080
```

Zero packets. The rule is correct, but it sits on the wrong road. The cause is one line in the `nat`
table:

```console
# iptables -t nat -S DOCKER
-A DOCKER ! -i docker0 -p tcp -m tcp --dport 8080 -j DNAT --to-destination 172.17.0.2:80
```

**The fix that fixes nothing.** Docker offers the `DOCKER-USER` chain, evaluated before its own. The first
idea is to write `-p tcp --dport 8080 -j DROP` there. I tried it: the container still answers and the
counter stays at zero. In `forward` DNAT has already happened, and the destination port has become 80.

## The defense

**1. Don't publish what you don't need.** Two containers on the same user-defined Docker network talk to
each other by name, without `-p`. If only the host needs the port, or a reverse proxy running there, bind
it to localhost:

```bash
docker run -d --name web -p 127.0.0.1:8080:80 web
```

From the external client the connection times out, from the host it works. With versions before 28.0.0 this
was not enough: the documentation warns that hosts on the same network segment could also reach ports
published to localhost.

**2. Change the default.** That way a hastily written `-p 8080:80` exposes nothing. In
`/etc/docker/daemon.json`:

```json {hl_lines=[2,4]}
{
  "ip": "127.0.0.1",
  "default-network-opts": {
    "bridge": { "com.docker.network.bridge.host_binding_ipv4": "127.0.0.1" }
  }
}
```

You need both: `ip` applies to the default bridge, the second to networks created after the daemon
restarts, including Compose ones. Existing networks do not change and Swarm services ignore the setting.
It is a default, not a ban: `-p 0.0.0.0:8082:80` still opens the port.

**3. Filter on the original port.** Connection tracking remembers the initial destination, and
`DOCKER-USER` can use it:

```bash {hl_lines=[2]}
iptables -I DOCKER-USER -i eth0 -p tcp \
  -m conntrack --ctorigdstport 8080 --ctdir ORIGINAL -j DROP
```

This time the counter goes up and the client stays out. Rules added this way, however, vanish when the
machine reboots, and one rule per port to close is a list somebody will forget to update.

**4. Default deny with nftables.** The opposite is better: all published ports are closed, except the
listed ones. A table of your own does not touch Docker's (`aperte` means "open", `pubblicate`
"published"):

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

In order: ports open to everyone, port 8080 for administrators only, the rest dropped and logged.
`ct status dnat` selects translated connections, so replies to traffic started by the containers are left
alone. Replace `eth0` with your external interface; if you have more than one, list them all.

The mechanism holds thanks to an asymmetry in nftables: a `drop` is final, while an `accept` only counts
for that chain and the packet continues to the following ones. The table can therefore take permissions
away from Docker, but not grant them.

In my tests `192.0.2.50` got in and `192.0.2.51` did not. A second container published on 8443 was closed
from birth. The table survived `ufw reload` and a Docker restart, and it also worked with
`--firewall-backend nftables`, where `DOCKER-USER` does not exist.

To make it permanent, save it in a file loaded at boot, but **without** `flush ruleset`: that command,
found in many sample `/etc/nftables.conf` files, deletes Docker's rules too.

**5. Check from outside.** No command on the host replaces a test from the outside. For the inventory:

```bash
docker ps --format '{{.Names}}\t{{.Ports}}' | grep -E '0\.0\.0\.0|\[::\]'
```

Every line is a port published on all interfaces. Then confirm with a
[scan]({{< relref "post/port-scanning-nmap-detection" >}}) from another machine of yours. If you have an
upstream firewall, such as a cloud provider's security group, use it: Docker cannot modify it.

## Lab

No Docker needed: three namespaces and the same DNAT rule are enough. The names are `fuori` (outside),
`host` and `cont`; the chains are `ingresso` (ingress), `locale` (local) and `inoltro` (forwarding). As
root, in a virtual machine:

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

1. The last line prints `200`, yet `locale` drops everything. What does its counter say?
2. Add the rule `tcp dport 8080 drop` to `inoltro`. What happens? How should it be rewritten?
3. Delete the `ingresso` chain and try again. Where does the packet end up now?

{{< rawhtml >}}
<details><summary>Solution</summary>
<ol>
<li>Zero (<code>ip netns exec host nft list chain inet lab locale</code>): the packets go through
<code>forward</code>, not <code>input</code>.</li>
<li>The client still gets <code>200</code>, because after DNAT the port is 80.
<code>ct original proto-dst 8080 drop</code> works. <code>tcp dport 80 drop</code> blocks too, but it hits
port 80 of every container.</li>
<li>Without DNAT the packet really is for the host: it reaches <code>input</code>, the
<code>locale</code> counter goes up and the policy drops it. This is the behaviour you expected from
ufw.</li>
</ol>
To clean up: stop the Python process, then <code>ip netns del fuori; ip netns del host; ip netns del cont</code>.
</details>
{{< /rawhtml >}}

## Conclusion

ufw and Docker both do their job, but on two different roads of the same kernel. The rule to remember is
that a firewall only protects the traffic that crosses it: before trusting a `DENY`, check whether the
counter moves. For most servers two habits are enough, publishing on `127.0.0.1` and keeping a table that
denies translated ports by default. [Microsegmentation]({{< relref "post/network-microsegmentation" >}})
between containers is the next step.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
