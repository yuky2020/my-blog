---
title: "WireGuard mesh: chi distribuisce le chiavi controlla la rete"
description: "In una mesh WireGuard il tunnel è solido, ma chi distribuisce chiavi e AllowedIPs decide chi è chi. Come un coordinatore compromesso ruba un IP con un comando, e come difendersi con una lista di peer firmata."
slug: "wireguard-mesh-control-plane"
date: 2026-12-23T09:00:00+02:00
lastmod: 2026-12-23T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - VPN
    - Zero Trust
    - Attacks
    - Hardening
keywords:
    - WireGuard
    - AllowedIPs
    - cryptokey routing
    - Tailnet Lock
image: "cover.png"
toc: true
math: true
links:
  - title: "WireGuard: Next Generation Kernel Network Tunnel"
    description: "Il whitepaper originale: cryptokey routing, roaming degli endpoint e handshake."
    website: https://www.wireguard.com/papers/wireguard.pdf
  - title: "wg(8) — Linux manual page"
    description: "Il riferimento di AllowedIPs, PersistentKeepalive e del sottocomando syncconf."
    website: https://man7.org/linux/man-pages/man8/wg.8.html
  - title: "RFC 8445 — Interactive Connectivity Establishment (ICE)"
    description: "Il metodo standard per trovare un percorso diretto tra due host dietro NAT."
    website: https://www.rfc-editor.org/rfc/rfc8445.html
  - title: "Tailscale — Tailnet Lock white paper"
    description: "Come togliere al server di coordinamento il potere di aggiungere nodi da solo."
    website: https://tailscale.com/docs/concepts/tailnet-lock-whitepaper
---

## Perché conta

Un tunnel [WireGuard]({{< relref "post/wireguard-vpn" >}}) tra due sedi si configura a mano: due chiavi
pubbliche, due file, fine. Con venti portatili e dieci server non si può più, e nasce la **mesh**: ogni
nodo parla direttamente con ogni altro, senza passare da un concentratore. Il numero di tunnel cresce
con il quadrato dei nodi:

$$T = \frac{n(n-1)}{2} \qquad n = 30 \Rightarrow T = 435$$

Ogni tunnel richiede una voce `[Peer]` su entrambi i lati, quindi 870 voci da tenere coerenti. Nessuno lo
fa a mano: serve un **coordinatore** che raccolga le chiavi pubbliche e le distribuisca. Può essere un
prodotto come Tailscale, un server self-hosted o un playbook Ansible.

Qui si sposta il rischio. Il coordinatore non vede le chiavi private né il traffico, e per questo lo si
considera spesso innocuo. Ma decide *quale chiave corrisponde a quale IP*, e in WireGuard questa è
l'intera definizione di identità.

## Come funziona

WireGuard non ha utenti né certificati. Ha il **cryptokey routing**: una tabella che associa a ogni chiave
pubblica una lista di prefissi, gli `AllowedIPs`. La stessa tabella vale nei due sensi:

- **in uscita** è una tabella di routing: il pacchetto per `10.9.0.1` si cifra per il peer che possiede
  quell'IP;
- **in ingresso** è una ACL: un pacchetto decifrato si accetta solo se la sorgente interna appartiene al
  peer che lo ha inviato.

Il protocollo garantisce che chi risponde da `10.9.0.1` possieda la chiave associata. Non può sapere se
l'associazione sia quella *giusta*: si fida di chi ha scritto la tabella.

```mermaid
flowchart TD
    C["Coordinatore<br/>chiavi pubbliche, AllowedIPs, endpoint"]
    A["Nodo A<br/>10.9.0.1"]
    B["Nodo B<br/>10.9.0.2"]
    C -.->|control plane| A
    C -.->|control plane| B
    A <-->|tunnel cifrato| B
```

Il coordinatore distribuisce anche gli **endpoint**, cioè gli indirizzi pubblici. Se due nodi sono dietro
NAT, ciascuno scopre il proprio indirizzo esterno con STUN e poi entrambi si inviano pacchetti nello
stesso momento, così ogni NAT crea la mappatura in uscita: è l'*hole punching*, standardizzato in ICE
(RFC 8445). Quando non riesce si passa da un relay. Il relay
inoltra pacchetti già cifrati end-to-end, ma vede i metadati: chi parla con chi, quando e quanto.

## L'attacco

L'attaccante ha compromesso il coordinatore, o la pipeline che genera i file. Non può decifrare nulla di
quanto già passa, ma può inviare a B un nuovo peer. Un dettaglio rende l'attacco pulito: in WireGuard un
prefisso appartiene a **un solo peer per interfaccia**. Assegnarlo a un altro lo toglie al precedente,
senza errori né avvisi.

```bash
# Su B: 10.9.0.1 appartiene ad A, poi il coordinatore compromesso distribuisce un peer in più
wg set wg0 peer "$ROGUE_PUB" allowed-ips 10.9.0.1/32 endpoint 192.0.2.3:51820

# A è ancora in lista, ma senza indirizzi
wg show wg0 allowed-ips
# <chiave rogue>  10.9.0.1/32
# <chiave di A>   (none)
```

Da qui ogni connessione di B verso `10.9.0.1` finisce all'attaccante, cifrata e autenticata in modo
impeccabile. Un `ping` risponde, e il vero A non raggiunge più B: i suoi pacchetti si decifrano ancora,
ma la sorgente `10.9.0.1` non è più sua e vengono scartati. Se l'attaccante ripete l'operazione su A al
posto di B, si trova in mezzo e può inoltrare il traffico nei due sensi.

È l'equivalente dell'[ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) un livello più in
alto: la crittografia è intatta, è falsa la tabella che dice a chi parlare. Resta a proteggere solo ciò
che sta sopra, come la verifica della host key SSH o [mTLS]({{< relref "post/mtls-service-to-service" >}}).

## La difesa

### Firmare la lista dei peer

Il coordinatore deve poter *trasportare* la lista, non *deciderla*. La firma si appone altrove, con una
chiave che sul coordinatore non esiste, e ogni nodo la verifica prima di applicare. Tailscale chiama
questa idea **Tailnet Lock**: nodi fidati firmano le chiavi dei nuovi nodi, e gli altri rifiutano quelle
non firmate. In una mesh autogestita bastano `ssh-keygen -Y` e un file unico per tutti:

```ini
# serial: 42
[Peer]
PublicKey = <chiave pubblica di A>
AllowedIPs = 10.9.0.1/32
Endpoint = 192.0.2.1:51820
# ... una sezione [Peer] per ogni altro nodo
```

L'amministratore la firma dalla propria postazione con
`ssh-keygen -Y sign -f mesh_admin -n wg-mesh peers.conf`. Su ogni nodo, da root, questo script sostituisce
l'applicazione diretta della configurazione:

```bash {hl_lines=["11-12","16-17"]}
#!/usr/bin/env bash
# Uso: wg-mesh-apply peers.conf   (firma attesa in peers.conf.sig)
set -euo pipefail
umask 077
DIR=/etc/wireguard/mesh
IFACE=wg0

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp "$1" "$tmp/peers"; cp "$1.sig" "$tmp/peers.sig"

ssh-keygen -Y verify -f "$DIR/allowed_signers" -I mesh-admin \
    -n wg-mesh -s "$tmp/peers.sig" < "$tmp/peers"

new=$(sed -n '1s/^# serial: \([0-9]\{1,\}\)$/\1/p' "$tmp/peers")
old=$(cat "$DIR/serial" 2>/dev/null || echo 0)
[ -n "$new" ] && [ "$new" -gt "$old" ] ||
    { echo "serial non valido: ${new:-assente} <= $old" >&2; exit 1; }

cat "$DIR/interface.conf" "$tmp/peers" > "$tmp/full"
wg syncconf "$IFACE" "$tmp/full"
echo "$new" > "$DIR/serial"
```

Le righe evidenziate sono i due controlli. Il primo rifiuta una lista alterata. Il secondo rifiuta una
lista *autentica ma vecchia*: senza il numero di serie, il coordinatore potrebbe riproporre la versione di
ieri e riammettere un portatile rubato e già revocato. `interface.conf` contiene la sezione `[Interface]`
con la chiave privata, che non lascia mai il nodo; `allowed_signers` ha una sola riga,
`mesh-admin namespaces="wg-mesh" ssh-ed25519 AAAA...`.

`wg syncconf` applica solo le differenze, senza interrompere le sessioni attive. Resta un limite: un
coordinatore ostile può *non consegnare* gli aggiornamenti. Conviene quindi un allarme sui nodi il cui
serial resta indietro.

### Filtrare dentro la mesh

Essere nella mesh non deve voler dire raggiungere tutto. `AllowedIPs` lega un IP a una chiave ma non
conosce porte: quelle spettano a [nftables]({{< relref "post/stateful-firewalls-nftables" >}}), che qui può
fidarsi dell'IP sorgente perché WireGuard lo ha già verificato.

```nft {hl_lines=[5,6]}
table inet mesh {
    chain input {
        type filter hook input priority filter; policy accept;
        iifname "wg0" ct state established,related accept
        iifname "wg0" ip saddr 10.9.0.1 tcp dport 22 accept
        iifname "wg0" counter drop
    }
    chain forward {
        type filter hook forward priority filter; policy accept;
        iifname "wg0" oifname "wg0" counter drop
    }
}
```

Da `10.9.0.1` si accetta solo SSH, il resto si scarta e si conta. La catena `forward` impedisce al nodo di
fare da ponte tra altri due peer. La regola va scritta su ogni nodo, ed è il punto: con il filtro locale
un nodo compromesso non eredita l'accesso a tutta la rete, come nella
[microsegmentazione]({{< relref "post/network-microsegmentation" >}}).

Un esempio aperto da studiare è [OpenSASE](https://github.com/yuky2020/opensase), che deriva per ogni tunnel WireGuard una
pre-shared key ibrida post-quantum e distribuisce ai nodi policy firmate dal control plane.

## Lab

Tre namespace (`a`, `b`, `x`) collegati da un bridge, con WireGuard su `192.0.2.1-3` e porta 51820:

1. Configura il tunnel tra `a` (10.9.0.1) e `b` (10.9.0.2) e verifica il `ping`. Poi assegna `10.9.0.1`
   anche a `x` e, su `b`, aggiungi il suo peer come nell'attacco. Chi risponde al `ping` di `b`?
2. Applica su `b` una lista firmata con serial 42. Poi sostituisci una chiave nel file, tenendo la vecchia
   firma, e riprova.
3. Firma regolarmente una lista con serial 41 e applicala. Perché viene rifiutata se la firma è valida?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>Risponde <code>x</code>: <code>tcpdump -ni wg0 icmp</code> nel suo namespace mostra le echo request
di <code>b</code>. Il <code>ping</code> da <code>a</code> verso <code>b</code> perde invece il 100% dei
pacchetti, e <code>wg show wg0 allowed-ips</code> su <code>b</code> riporta <code>(none)</code> accanto
alla chiave di <code>a</code>. Quel <code>(none)</code> è un ottimo indicatore da monitorare.</li>
<li>La prima lista passa con <code>Good "wg-mesh" signature for mesh-admin</code>, e il peer rogue sparisce
perché <code>syncconf</code> rimuove ciò che non è in lista. La seconda si ferma con
<code>Signature verification failed: incorrect signature</code>: <code>set -e</code> interrompe lo script
prima di toccare l'interfaccia.</li>
<li>La firma prova chi ha scritto la lista, non che sia l'ultima. Lo script risponde
<code>serial non valido: 41 &lt;= 42</code> e blocca il rollback.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusione

WireGuard risolve bene il problema del canale e lascia volutamente fuori quello della distribuzione delle
chiavi. In una mesh, quel compito lasciato fuori diventa il vero perimetro: chi scrive gli `AllowedIPs`
assegna le identità. Tre misure riportano il coordinatore al ruolo di postino: lista firmata altrove,
numero di serie contro il rollback, filtro locale su ogni nodo. La stessa domanda vale per qualunque VPN
gestita: se domani il server di coordinamento fosse ostile, che cosa potrebbe aggiungere alla vostra rete?

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
