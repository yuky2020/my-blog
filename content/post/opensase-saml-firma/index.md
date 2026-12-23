---
title: "La firma era valida, l'amministratore no"
description: "Uno stagista aggiunge una riga accanto a un documento firmato e diventa amministratore. L'attacco signature wrapping contro SAML, rifatto in miniatura."
slug: "opensase-saml-firma"
date: 2026-12-23T20:17:00+01:00
lastmod: 2026-12-23T20:17:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - SAML
    - XML
    - Python
keywords:
    - "XML signature wrapping"
    - "SAML"
    - "SSO"
    - "firma XML"
image: "cover.png"
toc: true
links:
  - title: "ADR-0047 di OpenSASE"
    description: "L'accesso con SAML 2.0."
    website: https://yuky2020.github.io/opensase/adr/0047-saml/
---

## Il problema: la firma è valida, il documento no

SAML è il protocollo con cui moltissime aziende gestiscono l'accesso unico. Il provider di identità consegna al
browser un documento XML: "questa persona è lo stagista, gruppo lettori", firmato. Il browser lo porta
all'applicazione, che verifica la firma e apre.

Il documento passa per le mani dell'utente. Modificarlo non serve, perché la firma non tornerebbe più. Ma se,
invece di modificarlo, ci **aggiungesse qualcosa accanto**?

## L'attacco: la busta doppia

Una firma XML non copre per forza tutto il documento. Contiene un riferimento: "firmo l'elemento con
identificativo `a1`". Il resto non è coperto.

Allora lo stagista prende la sua risposta, vera e firmata, e ci infila **davanti** una seconda dichiarazione:
"questa persona è amministratore". Senza firma.

```mermaid
flowchart TB
    subgraph R["Risposta SAML"]
        F["ico:attaccante a2: amministratore<br/>nessuna firma"]
        V["ico:certificato a1: lettore<br/>firma valida"]
    end
    R --> C1["ico:lente Controllo firma<br/>trova a1: valida"]
    R --> C2["ico:documento Lettura dati<br/>prende la prima: a2"]
    C1 --> X["ico:allarme Accesso da amministratore"]
    C2 --> X
    style X fill:#fde2e4,stroke:#e63946
```

L'applicazione si fa due domande. "C'è una firma valida?" Sì, quella di `a1`. "Che cosa dice il documento?" E
legge la prima dichiarazione, `a2`. Entrambe le risposte sono corrette. Insieme sono un disastro.

Si chiama **XML signature wrapping**, è noto da molti anni e ha colpito parecchie librerie diffuse.

## La difesa

Il principio è uno: **si legge solo ciò che si è verificato**. Il controllo della firma non deve rispondere
"sì", ma restituire *l'elemento* firmato, e il resto del programma deve lavorare su quello.

OpenSASE usa una libreria esistente per la parte crittografica, con impostazioni severe:

- la risposta deve corrispondere a una **richiesta partita da noi**, ricordata per dieci minuti;
- destinatario e pubblico devono essere quelli giusti, per non accettare documenti nati per un'altra applicazione;
- le firme con **SHA-1** sono rifiutate;
- gli orologi possono differire di due minuti al massimo.

L'ultimo punto ha richiesto codice in più: la libreria ne ammette tre, con un'impostazione globale. Invece di
cambiarla per tutti, il controllo viene rifatto a parte.

## Fidarsi, ma provare

Usare una libreria non chiude il discorso. La si può configurare male, e un aggiornamento può cambiare
comportamento. Per questo tra i test c'è un provider finto che costruisce **risposte malevole**: la
dichiarazione falsa prima di quella vera, dopo, o infilata in una risposta già firmata. E poi quella con SHA-1 e
quella senza firma.

Ognuna deve ricevere un rifiuto. Se un giorno una dovesse passare, si romperebbe la build, non l'azienda di
qualcuno.

## Che cosa non copre

- **Un provider compromesso.** Se la chiave che firma è rubata, ogni bugia è autentica.
- **L'uscita unica.** Chiudere la sessione nel provider non chiude quella del portale, che dura al massimo
  un'ora.
- **L'accesso iniziato dal provider.** Molte aziende hanno un pannello con le icone delle app. Qui non funziona,
  per scelta: senza una richiesta nostra non si può verificare a che cosa risponde il documento.

## Lab

L'attacco in miniatura. Il formato è inventato e la firma è un HMAC, per restare nella libreria standard. Salvate
come `busta_doppia.py`:

```python
import hashlib
import hmac
import xml.etree.ElementTree as ET

CHIAVE = b"chiave del provider"  # HMAC al posto di RSA, per brevità


def impronta(asserzione):
    copia = ET.fromstring(ET.tostring(asserzione))
    for f in copia.findall("Firma"):
        copia.remove(f)
    return hmac.new(CHIAVE, ET.tostring(copia), hashlib.sha256).hexdigest()


def asserzione(id_, utente, gruppo, firmata):
    a = ET.Element("Asserzione", ID=id_)
    ET.SubElement(a, "Utente").text = utente
    ET.SubElement(a, "Gruppo").text = gruppo
    if firmata:
        valore = impronta(a)
        ET.SubElement(a, "Firma", Rif=id_).text = valore
    return a


def firmate(doc):
    for a in doc.iter("Asserzione"):
        f = a.find("Firma")
        if f is not None and f.get("Rif") == a.get("ID"):
            if hmac.compare_digest(f.text, impronta(a)):
                yield a


def ingenuo(doc):
    """'C'è una firma valida?' e poi legge la prima asserzione."""
    if not list(firmate(doc)):
        return "rifiutato"
    a = doc.find("Asserzione")
    return f"{a.findtext('Utente')} ({a.findtext('Gruppo')})"


def attento(doc):
    """Una sola asserzione, e si leggono solo i dati firmati."""
    tutte, buone = list(doc.iter("Asserzione")), list(firmate(doc))
    if len(tutte) != 1 or len(buone) != 1:
        return "rifiutato"
    return f"{buone[0].findtext('Utente')} ({buone[0].findtext('Gruppo')})"


vera = asserzione("a1", "stagista", "lettori", firmata=True)
falsa = asserzione("a2", "stagista", "amministratori", firmata=False)

onesta, avvolta = ET.Element("Risposta"), ET.Element("Risposta")
onesta.append(vera)
avvolta.extend([falsa, vera])

for nome, doc in (("onesta", onesta), ("avvolta", avvolta)):
    print(f"{nome:8} ingenuo: {ingenuo(doc):28} attento: {attento(doc)}")

vera.find("Gruppo").text = "amministratori"
print("modificata e basta:", ingenuo(onesta))
```

Eseguitelo con `python3 busta_doppia.py`:

```text
onesta   ingenuo: stagista (lettori)           attento: stagista (lettori)
avvolta  ingenuo: stagista (amministratori)    attento: rifiutato
modificata e basta: rifiutato
```

Il lettore ingenuo ha promosso uno stagista ad amministratore, **senza che nessuno rompesse la crittografia**.
L'ultima riga lo conferma: toccare il documento firmato non funziona. Aggiungergli un vicino, sì.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non scrivere un lettore XML più semplice e fatto in casa?</summary>
<p>Perché XML è pieno di angoli: commenti, spazi dei nomi, forme equivalenti dello stesso testo. La firma si
calcola su una versione "canonica" del documento, e ogni differenza tra chi verifica e chi legge è una falla
possibile. È il caso in cui conviene usare una libreria conosciuta, fissarne la versione e provarla con
documenti cattivi.</p>
</details>
{{< /rawhtml >}}

## Conclusione

"La firma è valida" non è mai una frase completa. Manca il complemento: valida **su che cosa**? Se il programma
non sa rispondere, non ha verificato niente.

La stessa domanda torna nel [prossimo capitolo]({{< relref "post/opensase-edge-senza-rete" >}}), con un file sul disco invece di un documento XML. Lì la firma era valida, e la
chiave per controllarla era dentro il file.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
