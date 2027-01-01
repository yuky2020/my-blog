# Wayfinder map: Network Security dal cavo in su

Label: wayfinder:map

## Destination

Serie di 12 post in italiano sulla network security pubblicata su matteobianchi.eu: ogni capitolo
segue lo schema del piano e usa le funzionalità di Stack previste, la build Hugo locale è verde
e il lavoro è in push sul repo.

## Notes

- Dominio: contenuti per un blog Hugo (tema Stack v3.34, Hugo module). Spec di partenza:
  [PLAN-network-security.md](../../PLAN-network-security.md).
- **Esecuzione dentro la mappa**: per scelta dell'utente questa mappa non si ferma alle decisioni.
  I ticket `task` comprendono anche la scrittura dei capitoli, un capitolo per ticket e per sessione.
- Skill da consultare: `grilling` + `domain-modeling` per i ticket HITL, `research` per i ticket research,
  `caveman` per lo stile delle risposte in chat (non per i post).
- Strumenti: `archetypes/post.md` per i nuovi capitoli, `scripts/make-cover.py` per le cover,
  Hugo extended per la build (non installato in sistema: usare un binario ufficiale).
- I post sono in italiano; slug e tag restano in inglese.
- Ogni capitolo, appena scritto, va linkato nella tabella della roadmap
  (`content/post/network-security-roadmap/index.md`) e nel "Prossimo nella serie" del capitolo precedente.

## Decisions so far

- [Lingua dei post](issues/01-post-language.md): italiano, termini tecnici in inglese, slug e tag in inglese.
- [Cover dei post](issues/02-cover-images.md): generate con `scripts/make-cover.py`, stile unico, 1600×900.
- [Sistema di commenti](issues/03-comments.md): resta Disqus.
- [Schema e funzionalità dei capitoli](issues/04-chapter-shape.md): schema in 6 sezioni, archetype, tassonomia controllata.
- [Build con Hugo latest](issues/05-hugo-latest-build.md): permesso HTML in `content/` e date dei `week_*` corrette; build verde.
- [SSH Certificates](../../content/post/ssh-certificates-ca/index.md): autenticazione SSH a breve vita con CA SSH (`ssh-keygen -s`, `TrustedUserCAKeys`), alternativa alle chiavi statiche di `authorized_keys`.
- [Capitoli 00 e 01](issues/06-chapters-00-01.md): roadmap e threat modeling scritti, build verde.
- [Ambiente di laboratorio per i capitoli](issues/11-lab-environment.md): containerlab + Open vSwitch per 02–10; GNS3 solo per DTP/CAM Cisco; VM libvirt per il cap. 11.
- [Calendario di pubblicazione](issues/07-publishing-schedule.md): settimanale di martedì, tutti retrodatati; serie 2026-07-21 → 2026-10-06; build esterna.
- [Sezione lab della roadmap](issues/15-roadmap-lab-section.md): post 0 aggiornato a containerlab + OVS.
- [Fatti tecnici e stesura dei capitoli](issues/13-write-chapter-02.md): scritti tutti i capitoli 02–11; build verde 447 pagine.
- [Articoli extra oltre la serie](issues/16-extra-articles.md): SSH hardening, WPA3, 802.1X/NAC, mTLS, eBPF.
- [Articoli extra, secondo lotto](issues/17-extra-articles-batch-2.md): DHCP snooping/DAI, SPF/DKIM/DMARC, microsegmentazione, SIEM, DNS tunneling.
- [Citare OpenSASE nei prossimi articoli](issues/18-mention-opensase.md): quando l'argomento è pertinente (SASE, ZTNA, WireGuard PQ, mTLS/SPIFFE, DLP, TLS inspection), citare il progetto open source dell'utente `yuky2020/opensase` con un link reale, senza forzarlo né duplicare i post `sase`/`sase-e-zero-trust`/`wireguard-vpn`.
- [Certificate Transparency](../../content/post/certificate-transparency/index.md): log pubblici, SCT, Merkle tree, CAA e monitoring (2026-10-09).
- [Encrypted Client Hello](../../content/post/encrypted-client-hello/index.md): SNI in chiaro, HPKE, record HTTPS e impatto su firewall/IDS (2026-10-10).
- [Honeypot e deception](../../content/post/honeypots-and-deception/index.md): honeypot, honeytoken, Cowrie, isolamento con nftables e alert al SIEM (2026-10-12).
- [Sicurezza IPv6: rogue RA e RA Guard](../../content/post/ipv6-security-ra-guard/index.md): Neighbor Discovery, rogue RA con scapy, RA Guard, nftables su bridge e hardening host (2026-10-13).
- [Port knocking e Single Packet Authorization](../../content/post/port-knocking-spa/index.md): knock sequence con set dinamici nftables, replay, SPA con fwknop (HMAC/AES) (2026-10-14).
- [Zeek e Network Security Monitoring](../../content/post/zeek-network-security-monitoring/index.md): event engine, log conn/dns/ssl, beaconing con coefficiente di variazione e script Notice (2026-10-15).
- [Web Application Firewall e OWASP CRS](../../content/post/web-application-firewall-owasp-crs/index.md): livello 7, anomaly scoring con KaTeX, evasione per divergenza di parsing, ModSecurity/Coraza e tuning dei falsi positivi (2026-10-16).
- [Port scanning con Nmap](../../content/post/port-scanning-nmap-detection/index.md): SYN/connect/UDP scan, tempo di scansione con KaTeX, set dinamici nftables e soglie Suricata (2026-10-19).
- [ICMP e sicurezza](../../content/post/icmp-security-filtering/index.md): tipi ICMP/ICMPv6, PMTUD, ricognizione, tunnel e redirect, filtro selettivo con nftables (2026-10-20).
- [NTP e sicurezza](../../content/post/ntp-security-nts/index.md): offset/delay con KaTeX, delay attack, amplificazione monlist, NTS (RFC 8915), chrony e nftables (2026-10-21).
- [DANE e TLSA](../../content/post/dane-tlsa-dnssec/index.md): ancoraggio dei certificati TLS nel DNS firmato DNSSEC, record TLSA, Postfix via DANE per SMTP, rotazione sovrapposta (2026-10-22).
- [Anti-spoofing: BCP 38 e uRPF](../../content/post/anti-spoofing-bcp38-urpf/index.md): ingress filtering, strict/feasible/loose uRPF, rp_filter, nftables e Cisco, test con hping3 (2026-10-23).
- [TLS inspection](../../content/post/tls-inspection-forward-proxy/index.md): forward proxy, peek/splice/bump con Squid, CA di intercettazione vincolata, verifica dei certificati reali (2026-10-26).
- [MTA-STS e TLS-RPT](../../content/post/mta-sts-tls-rpt/index.md): downgrade STARTTLS, policy HTTPS, testing/enforce, max_age con KaTeX, report TLS-RPT (2026-10-27).
- [SNMP e SNMPv3](../../content/post/snmp-security-snmpv3/index.md): community string, enumerazione e amplificazione, USM con key localization (KaTeX), authPriv, view e nftables (2026-10-27).
- [Spanning Tree sotto attacco](../../content/post/stp-attacks-bpdu-guard/index.md): elezione del root bridge, root takeover su una porta d'accesso, BPDU Guard e Root Guard su bridge Linux (2026-10-28).
- [Control plane protection](../../content/post/control-plane-policing/index.md): punt path, token bucket con KaTeX, flood verso BGP, ACL di infrastruttura, GTSM (RFC 5082) e CoPP con nftables (2026-10-29).
- [VRRP e HSRP sotto attacco](../../content/post/vrrp-hsrp-first-hop-attacks/index.md): elezione del master senza autenticazione, dirottamento del default gateway per preemption, GTSM, filtri nftables per interfaccia e `unicast_peer` di keepalived (2026-10-30).
- [MACsec e cifratura layer 2](../../content/post/macsec-layer2-encryption/index.md): 802.1AE, SecTAG e ICV, MKA, esaurimento del packet number con KaTeX, sniffing con bridge trasparente e configurazione `ip macsec` (2026-11-02).
- [RTBH e BGP Flowspec](../../content/post/rtbh-bgp-flowspec-ddos-mitigation/index.md): mitigazione DDoS a monte, community BLACKHOLE (RFC 7999), Flowspec (RFC 8955), configurazioni FRR e BIRD con prefix-list `/32` (2026-11-03).
- [BGP route leak: ruoli, OTC e ASPA](../../content/post/bgp-route-leaks-roles-aspa/index.md): valley-free con KaTeX, BGP Roles e attributo OTC (RFC 9234), configurazione FRR `local-role`, ASPA e lab con soluzione (2026-11-04).
- [OSPF sotto attacco](../../content/post/ospf-security-authentication/index.md): adiacenze false e LSA injection con scapy, costo SPF con KaTeX, HMAC-SHA (RFC 5709) con key-chain FRR, passive-interface e filtri nftables (2026-11-05).
- [SYN flood e SYN cookies](../../content/post/syn-flood-syn-cookies/index.md): backlog e tempo di permanenza con KaTeX, SYN cookies, sysctl, nftables synproxy e lab con soluzione (2026-11-06).
- [SSL stripping e HSTS](../../content/post/hsts-ssl-stripping/index.md): downgrade HTTPS→HTTP con bettercap, finestra di esposizione HSTS con KaTeX, preload list, rollout graduale e config nginx (2026-11-09).
- [QUIC e HTTP/3](../../content/post/quic-http3-security/index.md): UDP/443, Initial decifrabili, anti-amplification (fattore ≤ 3, KaTeX), Retry token, nginx `quic_retry`, nftables `reject` su UDP/443 (2026-11-10).
- [TCP RST injection e RFC 5961](../../content/post/tcp-reset-injection-rfc5961/index.md): attacchi blind in-window, pacchetti necessari con KaTeX, challenge ACK, TCP-AO, GTSM e filtri nftables con lab e soluzione (2026-11-12).
- [VXLAN e EVPN](../../content/post/vxlan-evpn-overlay-security/index.md): incapsulamento senza autenticazione, VTEP spoofing e flood-and-learn con scapy, allowlist nftables su UDP/4789 e EVPN (BGP) come control plane verificabile, lab con soluzione (2026-11-13). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [LLMNR, mDNS e NBT-NS poisoning](../../content/post/llmnr-mdns-poisoning/index.md): fallback di name resolution multicast, risposte non autenticate, cattura NetNTLMv2 con Responder, disattivazione via GPO/systemd-resolved, filtri nftables e canary di rilevazione, lab con soluzione (2026-11-16). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [DNS rebinding](../../content/post/dns-rebinding-attacks/index.md): same-origin policy legata al nome, rebinding con DNS a TTL basso, tempi con KaTeX, filtro `private-address` in Unbound/dnsmasq, validazione dell'header Host in nginx, lab con soluzione (2026-11-17). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [Egress filtering ed esfiltrazione](../../content/post/egress-filtering-data-exfiltration/index.md): default-deny in uscita, tempo di esfiltrazione con KaTeX, canali HTTPS/DNS/SSH, nftables + proxy esplicito Squid, flow record IPFIX e lab con soluzione (2026-11-18). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [Frammentazione IP](../../content/post/ip-fragmentation-attacks/index.md): frammenti tiny e overlapping, numero di frammenti con KaTeX, scapy, deframmentazione conntrack, filtri nftables e policy di reassembly Suricata, lab con soluzione (2026-11-19). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [Revoca dei certificati](../../content/post/certificate-revocation-ocsp-stapling/index.md): CRL e OCSP, soft-fail, OCSP stapling, Must-Staple (RFC 7633), finestra di esposizione con KaTeX, certificati a vita breve, nginx e openssl, lab con soluzione (2026-11-20). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [Rate limiting e ban automatici](../../content/post/rate-limiting-fail2ban-crowdsec/index.md): token bucket con KaTeX, meter nftables con set dinamici, fail2ban, CrowdSec, `limit_req` con 429 (RFC 6585), lab con soluzione (2026-11-23). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [SSH tunneling e pivoting](../../content/post/ssh-tunneling-pivoting/index.md): local/remote/dynamic forwarding, pivot da host compromesso, throughput TCP-over-TCP con KaTeX, `AllowTcpForwarding`/`PermitOpen`/`Match`, nftables per utente e lab con soluzione (2026-11-24). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [Network TAP, SPAN e port mirroring](../../content/post/network-tap-span-mirroring/index.md): TAP vs SPAN vs `tc mirred`, oversubscription con KaTeX, evasione per saturazione e sniffing sulla porta di monitoraggio, hardening dell'interfaccia di cattura, Suricata af-packet e lab con soluzione (2026-11-25). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [TACACS+ e RADIUS: AAA per gli apparati di rete](../../content/post/tacacs-radius-aaa-network-devices/index.md): differenze TACACS+/RADIUS, offuscamento MD5 con KaTeX, Blast-RADIUS (CVE-2024-3596), fallback locale e accounting dei comandi, lab con soluzione (2026-11-26). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [TLS 1.3 0-RTT e replay](../../content/post/tls-0rtt-replay-attacks/index.md): early data, assenza di forward secrecy e replay, anti-replay di RFC 8446, Bloom filter con KaTeX, header Early-Data e 425 Too Early (RFC 8470), nginx e lab con soluzione (2026-11-27).
- [Kerberos](../../content/post/kerberos-network-authentication/index.md): AS-REQ/TGT, TGS-REQ/Service Ticket, pre-autenticazione (RFC 6113), kerberoasting e AS-REP roasting, enctype AES vs RC4, hardening del KDC MIT e lab con soluzione (2026-11-30). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione. Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [NetFlow e IPFIX](../../content/post/netflow-ipfix-flow-analysis/index.md): flow record, exporter/collector, campionamento con KaTeX, softflowd + nfdump per scan, beaconing ed esfiltrazione, config IOS-XE e nftables per il collector, lab con soluzione (2026-12-01). Cover copiata da un altro post: `rsvg-convert` non disponibile nell'ambiente di questa sessione.
- [DNS RPZ e sinkholing](../../content/post/dns-rpz-sinkholing/index.md): Response Policy Zone, azioni NXDOMAIN/NODATA/passthru/sinkhole, BIND e Unbound (`respip`), propagazione con KaTeX, limiti (IP letterali, DoH) e nftables resolver-only, lab con soluzione (2026-12-02). Cover copiata da un altro post (`rsvg-convert` assente).
- [NTLM relay e SMB signing](../../content/post/ntlm-relay-smb-signing/index.md): relay dell'autenticazione NTLM, HMAC con KaTeX, ntlmrelayx, SMB signing (Samba/Windows), LDAP signing e channel binding, EPA, riduzione di NTLM verso Kerberos, nftables e lab con soluzione (2026-12-03). Cover copiata da un altro post (`rsvg-convert` assente).
- [Evil twin e rogue AP](../../content/post/evil-twin-rogue-ap-detection/index.md): SSID/RSSI come fiducia, path loss con KaTeX, deauth forgiata e clone con hostapd, EAP-TLS con CA fissata, 802.11w (PMF), WIDS con Kismet e lab con soluzione (2026-12-04). Cover copiata da un altro post (`rsvg-convert` assente).
- [Cyber Kill Chain applicata alla rete](../../content/post/cyber-kill-chain-network-defense/index.md): le sette fasi Lockheed Martin mappate su controlli di rete reali (reconnaissance, delivery, C2, actions on objectives), regola Suricata per beaconing, egress default-deny con nftables, lab su log Zeek con soluzione (2026-12-07). Cover copiata da un altro post (`rsvg-convert` assente).
- [HTTP/2 Rapid Reset](../../content/post/http2-rapid-reset/index.md): CVE-2023-44487, ciclo HEADERS/RST_STREAM che aggira MAX_CONCURRENT_STREAMS, costo con KaTeX, mitigazioni per tasso di reset in NGINX/Envoy/gRPC-Go, lab con h2load e soluzione (2026-12-08). Cover copiata da un altro post (`rsvg-convert` assente).
- [Slowloris e slow HTTP](../../content/post/slowloris-slow-http-attacks/index.md): esaurimento dei slot di connessione con Slowloris/R.U.D.Y./Slow Read, tasso minimo di connessioni con KaTeX, `mod_reqtimeout` e `client_header_timeout`, `limit_conn`/nftables, lab con `slowhttptest` e soluzione (2026-12-09). Cover copiata da un altro post (`rsvg-convert` assente).
- [TLS fingerprinting con JA3 e JA4](../../content/post/tls-fingerprinting-ja3-ja4/index.md): ClientHello in chiaro, JA3 (MD5) e permutazione delle estensioni con KaTeX, JA4 normalizzato, imitazione con utls/curl-impersonate, tshark, Zeek e Suricata, lab con soluzione (2026-12-10). Cover copiata da un altro post (`rsvg-convert` assente).
- [Tunnel GRE e IP-in-IP](../../content/post/gre-ipip-tunnel-security/index.md): incapsulamento senza autenticazione, iniezione con outer spoofato (scapy), MTU con KaTeX, tunnel di fallback del kernel, IPsec transport mode con strongSwan, nftables e sysctl, lab con soluzione (2026-12-11). Cover copiata da un altro post (`rsvg-convert` assente).
- [LLDP e CDP](../../content/post/lldp-cdp-discovery-protocol-security/index.md): neighbor discovery in chiaro, ricognizione passiva, frame forgiati con scapy, TTL e saturazione della tabella con KaTeX, VoIP hopping, disattivazione su porte utente IOS e `lldpd` rx-only, lab con soluzione (2026-12-14). Cover copiata da un altro post (`rsvg-convert` assente); URL esterni non verificabili da questa sessione (host bloccati), scelti tra fonti note.
- [PKI interna con ACME e step-ca](../../content/post/internal-pki-acme-step-ca/index.md): root offline e intermedia online, Name Constraints (RFC 5280), ACME (RFC 8555), certificati a 24 h con rinnovo automatico, esposizione/emissioni con KaTeX, provisioner `step-ca`, lab con soluzione (2026-12-15). Cover copiata da un altro post (`rsvg-convert` assente); URL esterni non verificabili da questa sessione, scelti tra fonti note.
- [Reti OT/ICS e Modbus](../../content/post/ot-ics-modbus-segmentation/index.md): modello Purdue, zone e conduit IEC 62443, Modbus/TCP senza autenticazione, throughput di polling con KaTeX, scrittura non autorizzata con Python, nftables default-deny, regole Suricata `modbus`, DMZ e Modbus/TCP Security, lab con soluzione (2026-12-16). Cover copiata da un altro post (`rsvg-convert` assente); URL esterni non verificabili da questa sessione, scelti tra fonti note.
- [IKEv2 e IPsec hardening](../../content/post/ikev2-ipsec-hardening-strongswan/index.md): PSK craccabile offline con tempo di brute force in KaTeX, aggressive mode IKEv1 con ike-scan, half-open SA flood, downgrade degli algoritmi, strongSwan con certificati, proposal rigide, PFS e cookie anti-DoS, nftables su UDP 500/4500, lab con soluzione (2026-12-17). Cover copiata da un altro post (`rsvg-convert` assente); build Hugo non verificata (hugo assente); URL esterni (RFC 7296, 8247, 8784, docs strongSwan) non verificabili da questa sessione, scelti tra fonti note.
- [SIP e VoIP security](../../content/post/sip-voip-security-srtp/index.md): digest MD5 e attacco offline (KaTeX), SIPVicious, toll fraud, nftables e Kamailio anti-flood/enumerazione, SRTP/SDES/DTLS-SRTP (2026-12-18).
- [UPnP e NAT-PMP](../../content/post/upnp-nat-pmp-port-mapping-risks/index.md): port mapping automatici (SSDP, SOAP AddPortMapping, NAT-PMP/PCP), probabilità di esposizione con KaTeX, `upnpc`/`natpmpc`, CallStranger (CVE-2020-12695), `miniupnpd` con `secure_mode` e allow/deny, nftables su 1900/5351 e lab con soluzione (2026-12-21). Cover copiata da un altro post (`rsvg-convert` assente); build Hugo non verificata (hugo assente); URL esterni non verificabili da questa sessione, scelti tra fonti note.
- [DNS cache poisoning e attacco Kaminsky](../../content/post/dns-cache-poisoning-kaminsky/index.md): TXID e porta sorgente come segreto di 32 bit, gare ripetibili con nomi inesistenti, probabilità di successo con KaTeX, scapy, randomizzazione, 0x20, DNS cookies, Unbound con validator e nftables, lab con soluzione (2026-12-22). Cover copiata da un altro post (`rsvg-convert` assente); build Hugo non verificata (hugo assente); URL esterni non verificabili da questa sessione, scelti tra fonti note.
- [BFD sotto attacco](../../content/post/bfd-security-authentication/index.md): rilevamento guasti rapido, macchina a stati e T_detect con KaTeX, pacchetto Down forgiato con scapy, GTSM (RFC 5082) con nftables, autenticazione keyed SHA1, timer e dampening, lab FRRouting (2026-12-23).
- [WireGuard mesh](../../content/post/wireguard-mesh-control-plane/index.md): cryptokey routing e AllowedIPs come identità, numero di tunnel con KaTeX, coordinatore compromesso che sottrae un IP, lista di peer firmata con `ssh-keygen -Y` e serial anti-rollback, nftables nella mesh, lab con soluzione (2026-12-23).
- [Trasferimenti di zona DNS: AXFR, TSIG e XoT](../../content/post/dns-zone-transfer-axfr-tsig/index.md): AXFR aperto e secondario come anello debole, TSIG con KaTeX, chiave per coppia di server, XoT (RFC 9103), lab con soluzione provato su BIND 9.18 (2026-12-24).
- [X-Forwarded-For e PROXY protocol](../../content/post/proxy-protocol-x-forwarded-for-spoofing/index.md): indirizzo del client dietro un proxy come dato falsificabile, lettura della lista da destra con KaTeX, bypass di allowlist e rate limit, `set_real_ip_from`, `expect-proxy` di HAProxy, nftables, lab con soluzione provato su nginx 1.24 e HAProxy (2026-12-25).
- [TunnelVision: DHCP option 121 contro la VPN](../../content/post/tunnelvision-dhcp-option-121-vpn-leak/index.md): CVE-2024-3661, prefisso più lungo e codifica delle rotte con KaTeX, fuga anche con le regole di `wg-quick`, difese con network namespace, policy routing, nftables e `UseRoutes=false`, lab con soluzione; attacco e difese provati con wireguard-go, dnsmasq e dhclient, impostazioni di networkd e NetworkManager non provate (2026-12-28).
- [Docker e firewall: porte pubblicate e ufw](../../content/post/docker-published-ports-firewall-bypass/index.md): DNAT in prerouting e regole ufw mai consultate, errore di porta in `DOCKER-USER`, `ctorigdstport`, bind su localhost e `daemon.json`, tabella nftables default-deny con `ct status dnat`, lab con soluzione; provato con Docker 29.10 (backend iptables e nftables) e ufw 0.36, esistenza degli URL confermata solo via ricerca (2026-12-29).
- [Esaurimento della tabella conntrack](../../content/post/conntrack-table-exhaustion/index.md): `nf_conntrack` come risorsa finita, tasso di riempimento con KaTeX ($N=r\cdot t$), `early_drop` che sfratta le voci non-ASSURED (quindi un flood di connessioni complete fa più danni di un SYN flood), difese con `ct count over` per sorgente, `ct timeout` con established a 7440s (floor RFC 5382 REQ-5) e `notrack` per il DNS senza stato, lab con soluzione; attacco e difese provati in namespace con nftables/conntrack-tools, cover generata con `make-cover.py` (glyph `wall`), build Hugo verde v0.133.0 (2026-12-30).

- [Terrapin: troncare l'handshake SSH](../../content/post/terrapin-attack-ssh-strict-kex/index.md): prefix truncation sul Binary Packet Protocol (CVE-2023-48795), scarto di sequenza con KaTeX ($\Delta_{\text{seq}}=1-1=0$), iniezione di `SSH_MSG_IGNORE` e cancellazione di `SSH_MSG_EXT_INFO`, perché colpisce solo `chacha20-poly1305` e CBC-EtM, strict key exchange (marcatori `kex-strict-{c,s}-v00@openssh.com`) con reset dei sequence number e rifiuto dei messaggi extra, lab con `ssh -vv`/`ssh-audit` provato su OpenSSH 9.6p1, build Hugo verde v0.133.0 (2026-12-31).

- [NAT slipstreaming: l'ALG che apre le porte](../../content/post/nat-slipstreaming-conntrack-alg/index.md): conntrack helper/ALG (FTP RFC 959, SIP RFC 3261) e il meccanismo delle expectation, probabilità con KaTeX che collassa perché la porta è *scelta* non indovinata, diagramma Mermaid del MitM browser→helper→attaccante, lettura di `/proc/net/nf_conntrack_expect`, difese: `nf_conntrack_helper=0` (default dal kernel 4.7), assegnazione esplicita `ct helper set` legata a host+porta, e `ct state related tcp dport >= 1024` per non aprire verso porte privilegiate, lab in due namespace con soluzione; ruleset nftables (`ct helper`) compilato e caricato pulito in namespace, ma il sysctl `nf_conntrack_helper` e l'expectation end-to-end non riproducibili in questo container (modulo conntrack non caricabile, niente `/lib/modules`), URL RFC/kernel/netfilter reali scelti tra fonti note, build Hugo verde v0.133.0 (2027-01-01).

## Not yet specified

- **Immagini dentro i post.** Le gallerie richiedono screenshot dei lab (Wireshark, Suricata):
  dipendono dall'ambiente di lab e da chi li produce.
- **Serie come oggetto del sito.** Forse serve un tag o una tassonomia `series` con una pagina
  dedicata, oltre alla roadmap. Da valutare dopo 3–4 capitoli.
- **Video.** Lo shortcode `youtube`/`video` è previsto in alcuni capitoli, ma non è chiaro chi
  registra le demo.

## Out of scope

- Rivedere o tradurre i ~40 post esistenti del 2026 (generici, tutti con la stessa data): è un'altra
  iniziativa, non serve alla serie.
- Cambiare tema o sistema di commenti.
- Build e deploy del sito: li fa uno script esterno che prende il repo e lo ricostruisce
  (indicazione dell'utente, 2026-10-08). La mappa si occupa solo degli articoli.
