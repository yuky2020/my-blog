---
title: "Dove si tiene la chiave che può imitare ogni sito"
description: "Per ispezionare il traffico HTTPS serve una chiave capace di fingersi qualunque sito. Come OpenSASE la divide in tre, e perché rubarne un pezzo dura al massimo una settimana."
slug: "opensase-chiave-ispezione"
date: 2026-12-23T20:01:00+01:00
lastmod: 2026-12-23T20:01:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - TLS
    - PKI
    - Python
keywords:
    - "TLS inspection"
    - "certificato intermedio"
    - "PKI"
    - "path length"
image: "cover.png"
toc: true
links:
  - title: "ADR-0018 di OpenSASE"
    description: "L'ispezione TLS sull'Edge."
    website: https://yuky2020.github.io/opensase/adr/0018-tls-inspection/
---

## Il problema: una chiave che può imitare chiunque

Per controllare che cosa c'è dentro il traffico HTTPS, qualcuno lo deve aprire. Il meccanismo è noto:
l'Edge risponde al browser al posto del sito, con un certificato creato al volo, e apre una seconda
connessione verso il sito vero. L'ho descritto in
[TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}).

Perché il browser accetti quel certificato, sul dispositivo va installata una **radice** aziendale. E chi ha
la chiave di quella radice può fingersi qualunque sito: la banca, la posta, il sito del medico.

La domanda interessante, quindi, non è come si ispeziona. È **dove sta quella chiave**, e che cosa succede
il giorno in cui un Edge viene compromesso.

## La strada comoda

La soluzione più semplice è copiare la radice su ogni Edge. Funziona subito, ed è pessima. Gli Edge sono le
macchine più esposte: stanno su Internet e leggono traffico di sconosciuti. Se ne cade uno, la radice va
sostituita su **tutti i dispositivi** dell'azienda, uno per uno.

## Tre livelli, tre durate

OpenSASE divide il potere in tre pezzi.

```mermaid
flowchart TB
    R["ico:lucchetto Radice del tenant<br/>non lascia mai il Control Plane"] -- "firma, ogni 7 giorni al massimo" --> I["ico:server Intermedio dell'Edge<br/>chiave creata sull'Edge"]
    I -- "firma, al volo" --> F["ico:certificato Certificato del sito<br/>valido 24 ore"]
    F --> B["ico:browser Browser"]
    style R fill:#fde2e4,stroke:#e63946
```

1. La **radice** resta sul Control Plane, dove il traffico degli utenti non passa.
2. Ogni Edge si crea una chiave propria e chiede un **certificato intermedio**. Vale 7 giorni. Il Control
   Plane lo firma solo se quell'Edge serve davvero quel tenant e se il tenant ha acceso l'ispezione.
3. Con l'intermedio, l'Edge firma i **certificati dei siti**, validi 24 ore.

L'intermedio porta un vincolo in più, la *lunghezza del percorso* a zero: può firmare siti, ma non altre
autorità. Senza, chi ruba quella chiave potrebbe crearsi una propria autorità di lunga durata.

Il risultato è un danno con una scadenza. Chi ruba tutto da un Edge può imitare siti per una settimana al
massimo, e solo verso i dispositivi dei tenant serviti da quell'Edge. Le radici sui dispositivi restano dove
sono.

## Due mondi separati

OpenSASE ha anche altri certificati, quelli con cui dispositivi ed Edge si riconoscono tra loro. Sarebbe
stato facile usare la stessa autorità per tutto.

Invece sono separate, nelle due direzioni. La radice di ispezione non può garantire l'identità di un
dispositivo. L'autorità dei dispositivi non può imitare un sito web. Una chiave rubata da una parte non
apre l'altra.

## E se l'Edge non ha il certificato?

Il Control Plane può essere irraggiungibile proprio alla prima connessione. A quel punto si può lasciar
passare il traffico senza guardarlo, oppure chiuderlo.

Qui OpenSASE **chiude**. Un'azienda che ha chiesto l'ispezione non deve scoprire dopo un mese che per
qualche ora non c'è stata. La connessione cade e nel registro compare il motivo,
`web:inspection-unavailable`.

Lo stesso vale nell'altra direzione: se il certificato del sito vero non è valido, l'Edge risponde con un
errore. Il browser non lo può più vedere, quindi tocca all'Edge non nasconderlo.

## Che cosa non copre

- **La settimana.** Per sette giorni una chiave rubata funziona. Accorciare la durata riduce il danno, ma
  anche il tempo che un Edge può passare senza Control Plane.
- **La privacy.** Tenere bene la chiave non rende l'ispezione meno invasiva. Per questo è spenta in partenza,
  si accende per tenant e ha un elenco di siti da non aprire mai, come banche e sanità.
- **Le app con certificato fissato.** Rifiutano la radice aziendale, e molte app Android ignorano quelle
  installate dall'utente. Vanno messe tra le eccezioni.

## Lab

Costruiamo la catena e mettiamoci nei panni di chi ha rubato la chiave dell'Edge. Serve la libreria
`cryptography`. Salvate come `catena.py`:

```python
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

ORA = datetime.now(timezone.utc)


def nome(n):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, n)])


def firma(soggetto, chiave, emittente, chiave_em, giorni, livelli):
    """livelli: quante CA possono stare sotto. None = non è una CA."""
    ca = x509.BasicConstraints(livelli is not None, livelli)
    return (x509.CertificateBuilder()
            .subject_name(nome(soggetto)).issuer_name(nome(emittente))
            .public_key(chiave.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(ORA).not_valid_after(ORA + timedelta(days=giorni))
            .add_extension(ca, critical=True)
            .sign(chiave_em, hashes.SHA256()))


def verifica(catena, radice, quando):
    """catena: dalla foglia in su, senza la radice."""
    for i, cert in enumerate(catena):
        sopra = catena[i + 1] if i + 1 < len(catena) else radice
        vincoli = sopra.extensions.get_extension_for_class(x509.BasicConstraints).value
        if not vincoli.ca:
            return "rifiutata: chi firma non è una CA"
        if vincoli.path_length is not None and i > vincoli.path_length:
            return "rifiutata: troppe CA in fila"
        if quando > cert.not_valid_after_utc:
            return "rifiutata: scaduta"
        try:
            cert.verify_directly_issued_by(sopra)
        except InvalidSignature:
            return "rifiutata: firma sbagliata"
    return "accettata"


k_radice, k_edge, k_foglia, k_ladro = (ec.generate_private_key(ec.SECP256R1())
                                       for _ in range(4))
radice = firma("Radice Acme", k_radice, "Radice Acme", k_radice, 3650, 1)
edge = firma("Edge 1", k_edge, "Radice Acme", k_radice, 7, 0)
foglia = firma("sito.example", k_foglia, "Edge 1", k_edge, 1, None)

print("sito visitato oggi:       ", verifica([foglia, edge], radice, ORA))

# Il ladro ha la chiave dell'Edge. Prova a farsi una CA che duri dieci anni
sua = firma("CA del ladro", k_ladro, "Edge 1", k_edge, 3650, 0)
falso = firma("banca.example", k_foglia, "CA del ladro", k_ladro, 3650, None)
print("CA nascosta sotto l'Edge: ", verifica([falso, sua, edge], radice, ORA))

# Oppure firma direttamente un certificato lunghissimo
lungo = firma("banca.example", k_foglia, "Edge 1", k_edge, 3650, None)
print("foglia di dieci anni oggi:", verifica([lungo, edge], radice, ORA))
dopo = ORA + timedelta(days=8)
print("la stessa tra otto giorni:", verifica([lungo, edge], radice, dopo))
```

Eseguitelo con `python3 catena.py`:

```text
sito visitato oggi:        accettata
CA nascosta sotto l'Edge:  rifiutata: troppe CA in fila
foglia di dieci anni oggi: accettata
la stessa tra otto giorni: rifiutata: scaduta
```

Guardate la terza riga. Con la chiave rubata si può davvero firmare un certificato di dieci anni, e oggi
viene accettato. Ma ogni certificato vale quanto **tutta** la catena sopra di lui: scaduto l'intermedio,
cade anche quello.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non revocare il certificato rubato, invece di aspettare che scada?</summary>
<p>La revoca funziona se chi verifica va a controllarla, e i browser non lo fanno in modo affidabile, tanto meno
per una radice aziendale privata. Una scadenza breve non dipende dalla buona volontà di nessuno. È lo stesso
motivo per cui anche i certificati pubblici durano sempre meno.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Non si può rendere innocua una chiave del genere. Si può decidere quante copie ne esistono, quanto durano e
che cosa resta in piedi quando se ne perde una.

Una volta aperto il traffico, l'Edge legge la richiesta vera. E scopre che la richiesta può mentire: nel
[prossimo capitolo]({{< relref "post/opensase-richiesta-bugiarda" >}}) una connessione aperta per un sito ne chiede un altro.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
