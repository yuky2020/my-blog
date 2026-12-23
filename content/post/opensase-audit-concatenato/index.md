---
title: "Un registro che si accorge se lo modificate"
description: "Chi entra in un database può cancellare le proprie tracce. Come OpenSASE concatena il registro delle azioni con SHA-256, e perché la catena da sola non basta."
slug: "opensase-audit-concatenato"
date: 2026-12-23T13:17:00+01:00
lastmod: 2026-12-23T13:17:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - OpenSASE
    - Audit
    - Hashing
    - Logging
keywords:
    - audit log
    - hash chain
    - tamper evident
    - registro a prova di manomissione
    - SHA-256
image: "cover.png"
toc: true
links:
  - title: "ADR-0028 di OpenSASE"
    description: "La catena, l'ancora e la verifica."
    website: https://yuky2020.github.io/opensase/adr/0028-audit-hash-chain/
  - title: "RFC 9162, Certificate Transparency"
    description: "La stessa esigenza su scala mondiale, con un albero al posto della catena."
    website: https://www.rfc-editor.org/rfc/rfc9162
---

## Il problema: il registro sta con ciò che descrive

Ogni modifica fatta da un amministratore di OpenSASE finisce in un registro: chi, quando, che cosa e con
quale esito. Se un dispositivo sparisce, si sa chi l'ha tolto.

Il registro però sta nello stesso database dei dati. Chi riesce a scriverci può togliere un dispositivo e,
subito dopo, la riga che lo racconta. Il registro serve proprio il giorno in cui qualcuno è entrato, cioè il
giorno in cui è meno affidabile.

Impedire la modifica è difficile: chi controlla la macchina controlla tutto. L'obiettivo realistico è un
altro. **Non impedire, ma rendere evidente.**

## La catena

Ogni riga contiene l'[impronta]({{< relref "post/hashing-e-integrita" >}}) di quella prima, e calcola la
propria includendola:

$$h_n = \text{SHA-256}(h_{n-1} \,\|\, \text{riga}_n)$$

```mermaid
flowchart LR
    Z["32 byte a zero"] --> A["riga 1<br/>h1"]
    A --> B["riga 2<br/>h2 usa h1"]
    B --> C["riga 3<br/>h3 usa h2"]
    C --> T(("testa"))
```

Se cambiate la riga 2, la sua impronta non torna più. Se aggiustate anche quella, non torna la 3. Per
nascondere una modifica bisogna riscrivere tutto da lì in poi.

È la stessa idea delle blockchain, senza tutto il resto: niente rete, niente consenso, un solo autore.

## Il dettaglio che si sbaglia sempre

Che cosa si mette, di preciso, dentro l'hash? La tentazione è incollare i campi uno dopo l'altro. Ma allora
`("anna", "PUT")` e `("ann", "aPUT")` diventano la stessa stringa, con la stessa impronta. Due righe
diverse sono indistinguibili.

La soluzione è scrivere la **lunghezza** prima di ogni campo. È noioso e indispensabile, e vale ogni volta
che si calcola un hash o una firma su più valori insieme.

## Dimenticare senza rompere

Un registro non può crescere per sempre, e conservare i dati più del necessario è un problema a sua volta.
Dopo 365 giorni le righe vecchie vanno cancellate. Ma cancellare è proprio ciò che la catena deve rilevare.

Il compromesso: si cancella **solo dall'inizio**, e l'impronta dell'ultima riga eliminata resta conservata
come *ancora*. La prima riga rimasta deve agganciarsi lì. Una cancellazione in mezzo continua a rompere
tutto.

## La catena non basta

Ora mettetevi nei panni di chi ha il database in mano. Togliete la vostra riga e poi **ricalcolate ogni
impronta** da quel punto. Il codice è pubblico, SHA-256 non ha segreti. Il risultato è una catena perfetta,
che racconta un'altra storia.

Una catena dimostra di essere coerente con sé stessa. Non dimostra di essere quella di ieri.

Serve un testimone fuori dal database. OpenSASE ne prevede due:

- **Il log del programma.** Ogni dieci minuti scrive la testa della catena. Se i log vengono spediti altrove,
  la copia è fuori dalla portata di chi è entrato.
- **Un appunto.** Si può annotare la testa dove si vuole, anche su un foglio, e mesi dopo chiedere: *la riga
  4021 aveva questa impronta?* La risposta è sì, no, oppure "è stata eliminata per scadenza".

Bastano 32 byte copiati altrove per proteggere tutta la storia precedente.

## Che cosa non copre

- **Gli ultimi minuti.** Tra una testa pubblicata e la successiva c'è una finestra in cui una modifica può
  passare inosservata.
- **Chi non porta fuori nulla.** Se nessuno raccoglie i log né annota la testa, resta solo la coerenza
  interna.
- **La verità delle righe.** La catena garantisce che la riga non sia cambiata, non che all'inizio fosse
  giusta. Chi controlla il programma può scriverne di false.
- **Il ripristino.** Sapere che manca una riga non la fa ricomparire. Per quello servono i backup.

## Lab

Salvate come `catena.py`:

```python
import hashlib
import struct


def impronta(prima, voce):
    h = hashlib.sha256(prima)
    for campo in voce:
        dati = campo.encode()
        h.update(struct.pack("!I", len(dati)) + dati)     # prima la lunghezza
    return h.digest()


def concatena(voci):
    prima, registro = bytes(32), []
    for v in voci:
        prima = impronta(prima, v)
        registro.append((v, prima))
    return registro


def verifica(registro):
    prima = bytes(32)
    for n, (voce, scritta) in enumerate(registro, 1):
        prima = impronta(prima, voce)
        if prima != scritta:
            return f"rotto alla voce {n}"
    return "integro, testa " + prima.hex()[:12]


voci = [("anna", "PUT", "/policy"), ("mallory", "DELETE", "/devices/7"), ("anna", "GET", "/audit")]
reg = concatena(voci)
print("originale:          ", verifica(reg))
appuntata = reg[-1][1]                                    # copia tenuta altrove

modificato = [reg[0], (("anna", "DELETE", "/devices/7"), reg[1][1]), reg[2]]
print("autore cambiato:    ", verifica(modificato))
print("voce tolta:         ", verifica([reg[0], reg[2]]))

rifatto = concatena([voci[0], voci[2]])                   # ricalcola tutto
print("catena ricalcolata: ", verifica(rifatto))
print("contro la copia:    ", "uguale" if rifatto[-1][1] == appuntata else "DIVERSA, storia riscritta")

# Senza le lunghezze, due voci diverse danno la stessa impronta
a, b = ("anna", "PUT"), ("ann", "aPUT")
ingenua = lambda v: hashlib.sha256("".join(v).encode()).hexdigest()[:12]
print("senza lunghezze:    ", ingenua(a) == ingenua(b), " con:", impronta(b"", a) == impronta(b"", b))
```

Eseguitelo con `python3 catena.py`:

```text
originale:           integro, testa 5b07eac704b9
autore cambiato:     rotto alla voce 2
voce tolta:          rotto alla voce 2
catena ricalcolata:  integro, testa af1d35cddad2
contro la copia:     DIVERSA, storia riscritta
senza lunghezze:     True  con: False
```

La riga da guardare è la quarta: **integro**. Mallory ha tolto la propria cancellazione, ha ricalcolato
tutto e la verifica approva. Solo il confronto con la copia tenuta altrove lo scopre.

L'ultima riga mostra il problema dei campi incollati: senza lunghezze due voci diverse hanno la stessa
impronta, con le lunghezze no.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non usare un HMAC, così chi non ha la chiave non può ricalcolare?</summary>
<p>Aiuterebbe contro chi ha soltanto il database, per esempio un backup scrivibile. Ma il programma che
scrive le righe deve avere la chiave, e chi entra nella macchina la trova accanto al database. In cambio,
chiunque voglia verificare la catena avrebbe bisogno dello stesso segreto, e chi può verificare potrebbe
anche falsificare. Un testimone esterno resta necessario in ogni caso.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La crittografia qui fa una cosa sola: riduce un anno di storia a 32 byte. Il resto è organizzazione: portare
quei 32 byte in un posto che l'attaccante non raggiunge.

Finora abbiamo parlato di attacchi. Il [prossimo capitolo]({{< relref "post/opensase-solo-da-root" >}}) racconta un nemico più quotidiano: la versione 1.0.0
che superò tutti i controlli e funzionava solo da root. La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
