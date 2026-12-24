// Diagrammi mermaid con oggetti 3D: ogni nodo riceve il disegno adatto alle parole del suo testo.
// I disegni sono in static/ico (scripts/make-icons.py). Nel sorgente si può forzare: A["ico:server Testo"]; "ico:no" lo toglie.
import mermaid from "/lib/mermaid-11.12.2/mermaid.esm.min.js";

// Le prime tre righe hanno la precedenza; tra le altre vince la parola che compare prima nel testo.
const REGOLE = [
  ["attaccante", /attaccant|attacker|mallory|\bladro|\bevil|\bc2\b|botnet|malintenzionat|aggressor|intrus|\bthief|rogue|adversar|malicious/],
  ["bug", /malware|\bbug\b|exploit|vulnerabil|\bcve\b|injection|virus|ransomware|crash|compromess|malevol|poisoned|compromis/],
  ["stop", /\bdrop\b|\bdeny\b|bloccat|\bblocca|scarta|rifiut|negat|respint|revocat|\bnega\b|vietat|\bfallit|reject|\bstop\b|\bblock(s|ed)?\b|\bdiscard|refus|denied|revoked|forbidden|\bfail(s|ed)?\b|\bno access/],
  ["allarme", /allarm|\balert|notific|avvis|incident|\balarm|\bwarn|notif/],
  ["muro", /firewall|nftables|iptables|\bwaf\b|\bacl\b|perimetr|security group|netfilter|perimeter/],
  ["certificato", /certificat|\bca\b|\bcert\b|x\.?509|attestat|firma\b|firmat|\bsvid\b|\bpki\b|certificate|signature|\bsigned\b|attest/],
  ["chiave", /\bchiav|\bkey|\bkms\b|\bdek\b|\bkek\b|token|credenzial|password|\bsegret|secret|vault|passkey|\bhsm\b|\bpsk\b|credential|\bkeys\b/],
  ["posta", /e-?mail|\bposta\b|mittente|smtp|messaggi|phishing|\bmail\b|sender|\bmessages?\b/],
  ["telefono", /telefon|smartphone|\bmobile\b|android|\bios\b|\bphone/],
  ["utente", /utent|\buser|admin|persona|dipendent|operator|\banna\b|\balice\b|\bbob\b|sviluppator|\bprincipal\b|identit|account|cliente\b|\bteam\b|analist|ricevente|employee|developer|identity|customer|analyst|recipient|\bpeople\b|\bperson/],
  ["regole", /policy|\bregol|\bpdp\b|\bpep\b|rbac|\bruol|checklist|controll|baseline|requisit|compliance|autorizz|permess|\brules?\b|\broles?\b|\bchecks?\b|requirement|authoriz|permission/],
  ["container", /container|docker|\bpod\b|kubernetes|\bk8s\b|cluster|namespace|workload|immagin|registry|\bimages?\b/],
  ["database", /database|\bdb\b|\bsql|storage|bucket|\bs3\b|backup|\bsiem\b|archivi|record dns|corpus|dataset|elastic|\barchive|dns record/],
  ["disco", /\bdisco\b|\bssd\b|\bhdd\b|\bluks\b|partizion|volume|\bram\b|memoria|flash|\bdisk|partition|\bmemory\b/],
  ["switch", /switch|\bvlan|trunk|\bport[ae] (del|access)|bridge|\bl2\b/],
  ["router", /router|gateway|access point|\bap\b|\bedge\b|connector|\bnat\b|wi-?fi|\bisp\b/],
  ["documento", /\blog\b|\blogs\b|\bfile|document|report|sbom|registro|audit|\bcodice\b|sorgente|manifest|\bpdf\b|config|\briga\b|\bheader|testo|plaintext|source code|\bcode\b|\bline\b|\btext\b|\brecord\b/],
  ["globo", /internet|\bsito\b|\bdns\b|resolver|\bdomini|\bweb\b|name server|\bsite\b|website|\bdomain/],
  ["nuvola", /cloud|\baws\b|azure|\bgcp\b|\bvpc\b|\bsaas\b|\bcdn\b|provider/],
  ["portatile", /client|vittima|dispositiv|\bpc\b|laptop|portatile|host\b|endpoint|workstation|supplicant|homelab|victim|\bdevice/],
  ["browser", /browser|pagina|\bportal|dashboard|\bapp\b|applicazion|frontend|\burl\b|\bpage\b|application/],
  ["terminale", /shell|\bcli\b|terminal|comand|kernel|\bssh|syscall|script|processo|demone|systemd|runtime|\bcommand|\bprocess\b|daemon/],
  ["lente", /\bids\b|\bips\b|suricata|zeek|rileva|detect|scan|analis|analizz|monitor|osserva|ispezion|verifica|lookup|\btest\b|threat|cerca|analy[sz]|\bmonitor|observ|inspect|verif|search|\blooks? for/],
  ["scudo", /protett|sicur|zero trust|difes|protezion|hardening|\bmtls\b|protect|secur|defen[sc]e/],
  ["lucchetto", /cifra|\btls\b|tunnel|\bvpn\b|wireguard|ipsec|encrypt|\baes\b|\bhash|crypt|nonce|cipher/],
  ["pacchetto", /pacchett|\bpacket|\budp\b|\btcp\b|\bsyn\b|frame|artefatt|artifact|dipendenz|stampa|librer|\bpackage|dependenc|librar|\bprint/],
  ["orologio", /scaden|timeout|tempo|\battes|\bore\b|minut|durata|rotazion|expir|\btime\b|\bwait|\bhours?\b|minute|duration|rotation/],
  ["ok", /^ok\b|\bok\b|consent|accett|\ballow|permett|valid|inoltra|riuscit|pubblicat|\ballowed|\baccept|\bvalid|\bpass(es|ed)?\b|succe(ss|ed)|publish|forward/],
  ["ingranaggi", /build|pipeline|\bci\b|deploy|motore|engine|process|automa|\besegu|\bcalcola|scheduler|control plane|\bnodo\b|controller|servizio\b|\bapi\b|\bruns?\b|comput|\bnode\b|\bservice\b|\bagent\b/],
  ["server", /server|intranet|servizi|\bservice|backend|macchina|\bvm\b|proxy|risorsa|datacenter|\bbroker|machine|resource|\bservices\b/],
];
const oggetto = (testo) => {
  const forzato = testo.match(/^\s*ico:(\w+)\s*/);
  if (forzato) return [forzato[1] === "no" ? "" : forzato[1], testo.slice(forzato[0].length)];
  const t = testo.replace(/<br\s*\/?>/gi, " ").toLowerCase().trim();
  const primi = REGOLE.slice(0, 3).find(([, r]) => r.test(t));
  if (primi) return [primi[0], testo];
  let nome = "", dove = Infinity;
  for (const [n, r] of REGOLE) { const i = t.search(r); if (i >= 0 && i < dove) { nome = n; dove = i; } }
  return [nome, testo];
};

// I colori fissati nei vecchi sorgenti diventano quelli del tema, chiaro o scuro.
const buio = () => document.documentElement.dataset.tema === "dark";
const TINTE = {
  "#fde2e4": ["fill:#ffe6f3,stroke:#c2257f,color:#21222c", "fill:#51324d,stroke:#ff79c6,color:#f8f8f2"],
  "#1f6feb": ["fill:#dff5fb,stroke:#046a91,color:#21222c", "fill:#2f4a5a,stroke:#8be9fd,color:#f8f8f2"],
  "#e8f0fe": ["fill:#dff5fb,stroke:#046a91,color:#21222c", "fill:#2f4a5a,stroke:#8be9fd,color:#f8f8f2"],
  "#d8f3dc": ["fill:#dcf8e3,stroke:#1a7f3c,color:#21222c", "fill:#2d4d3d,stroke:#50fa7b,color:#f8f8f2"],
};
const tinte = (t) => t.replace(/stroke:#(d33|e63946)\b(?=[^\n]*$)/gim, (m, c, dove, tutto) =>
  /fill:/.test(tutto.slice(tutto.lastIndexOf("\n", dove) + 1, dove)) ? m : `stroke:${buio() ? "#ff79c6" : "#c2257f"}`).replace(/^(\s*(?:style|classDef)\s+\S+\s+)(.*fill:\s*(#[0-9a-f]{6}).*)$/gim, (riga, testa, resto, fill) => {
  const c = TINTE[fill.toLowerCase()];
  if (c) return testa + c[+buio()] + ",stroke-width:2px";
  return /[\s,]color:/.test(resto) ? riga : riga.replace(/;?\s*$/, ",color:#21222c");
});

const NODO = /([A-Za-z_][\w-]*)(\[\(|\[\[|\(\[|\(\(|\[|\()(?:"([^"]*)"|([^"[\](){}|]+))(\)\]|\]\]|\]\)|\)\)|\]|\))/g;
const conOggetti = (t) => t.split("\n").map((riga) => {
  if (/^\s*(subgraph|style|classDef|class|linkStyle|direction|flowchart|graph|end|click|%%)\b/.test(riga)) return riga;
  // Le etichette delle frecce restano come sono.
  return riga.split(/(\|[^|]*\||(?:--|-\.|==)\s*"[^"]*")/).map((pezzo, i) => i % 2 ? pezzo :
    pezzo.replace(NODO, (tutto, id, apri, q, s) => {
      const [nome, testo] = oggetto(q ?? s);
      return nome ? `${id}["<span class='og og-${nome}'></span>${testo.trim()}"]` : tutto.replace(/ico:no\s*/, "");
    })).join("");
}).join("\n");

const regola = document.createElement("style");
regola.textContent = [...new Set(REGOLE.map((r) => r[0]))].map((n) => `.og-${n}{background-image:url(/ico/${n}.webp)}`).join("");
document.head.append(regola);

// Sequenze: la scheda in alto si allunga per ospitare l'oggetto, la copia in fondo sparisce.
// (Mermaid 11.12 ignora sequence.height e mirrorActors, quindi si interviene sull'SVG.)
const ALTO = 76;
const attori = (svg) => {
  const schede = [...svg.querySelectorAll("rect.actor-top")];
  if (!schede.length) return;
  const vb = svg.getAttribute("viewBox").split(" ").map(Number);
  const nomi = schede.map((r) => oggetto(r.parentNode.querySelector("text.actor")?.textContent || "")[0]);
  const su = nomi.some(Boolean) ? ALTO : 0;
  schede.forEach((r, i) => {
    const x = +r.getAttribute("x"), y = +r.getAttribute("y"), w = +r.getAttribute("width");
    if (!nomi[i]) return;
    r.setAttribute("y", y - su); r.setAttribute("height", +r.getAttribute("height") + su);
    const img = document.createElementNS("http://www.w3.org/2000/svg", "image");
    for (const [k, v] of Object.entries({ href: `/ico/${nomi[i]}.webp`, x: x + w / 2 - 36, y: y - su + 14, width: 72, height: 72 })) img.setAttribute(k, v);
    r.after(img);
  });
  const fondo = [...svg.querySelectorAll("rect.actor-bottom")], giu = Math.max(0, ...fondo.map((r) => +r.getAttribute("height")));
  fondo.forEach((r) => r.parentNode.remove());
  vb[1] -= su; vb[3] += su - giu;
  svg.setAttribute("viewBox", vb.join(" "));
};

// Il titolo di un gruppo riceve una fascia propria sopra i nodi.
const titoli = (svg) => {
  const gruppi = [...svg.querySelectorAll("g.cluster")];
  if (!gruppi.length) return;
  let su = 0;
  gruppi.forEach((g) => {
    const r = g.querySelector("rect"), t = g.querySelector(".cluster-label"), h = +t?.querySelector("foreignObject")?.getAttribute("height") || 0;
    const m = t?.getAttribute("transform")?.match(/translate\(\s*([-\d.]+)[,\s]+([-\d.]+)/);
    if (!r || !m || !h) return;
    r.setAttribute("y", +r.getAttribute("y") - h); r.setAttribute("height", +r.getAttribute("height") + h);
    t.setAttribute("transform", `translate(${m[1]},${m[2] - h + 6})`); su = Math.max(su, h);
  });
  const vb = svg.getAttribute("viewBox").split(" ").map(Number);
  svg.setAttribute("viewBox", [vb[0], vb[1] - su, vb[2], vb[3] + su].join(" "));
};

const comuni = { fontSize: "16px" };
const scuri = { ...comuni, darkMode: true, background: "#2d303e", primaryColor: "#3d4157", primaryTextColor: "#f8f8f2", primaryBorderColor: "#6b7299", lineColor: "#a9b2d0", secondaryColor: "#3b3f54", tertiaryColor: "#2d303e", textColor: "#f8f8f2", noteBkgColor: "#4a4a3c", noteTextColor: "#f8f8f2", noteBorderColor: "#f1fa8c", edgeLabelBackground: "#2d303e", clusterBkg: "#343849", clusterBorder: "#6272a4", actorBkg: "#3d4157", actorBorder: "#6b7299", actorTextColor: "#f8f8f2", actorLineColor: "#6b7299", signalColor: "#8be9fd", signalTextColor: "#f8f8f2", labelBoxBkgColor: "#44475a", labelBoxBorderColor: "#bd93f9", labelTextColor: "#f8f8f2", loopTextColor: "#f8f8f2", activationBkgColor: "#bd93f9", activationBorderColor: "#bd93f9" };
const chiari = { ...comuni, background: "#f1f2f6", primaryColor: "#ffffff", primaryTextColor: "#21222c", primaryBorderColor: "#b9bfd6", lineColor: "#565b78", secondaryColor: "#e2f5fa", tertiaryColor: "#f6f6fa", textColor: "#21222c", noteBkgColor: "#fff9d6", noteTextColor: "#21222c", noteBorderColor: "#cdbf5a", edgeLabelBackground: "#f1f2f6", clusterBkg: "#e6e8f0", clusterBorder: "#a4a9c4", actorBkg: "#ffffff", actorBorder: "#b9bfd6", actorTextColor: "#21222c", actorLineColor: "#a4a9c4", signalColor: "#046a91", signalTextColor: "#21222c", labelBoxBkgColor: "#ffffff", labelBoxBorderColor: "#7a4fd0", labelTextColor: "#21222c", loopTextColor: "#21222c", activationBkgColor: "#7a4fd0", activationBorderColor: "#7a4fd0" };

const nodi = [...document.querySelectorAll("pre.mermaid")].map((n) => [n, 
  // "-.negato.->" perderebbe la o finale (mermaid la legge come punta della freccia): si mettono le virgolette.
  n.textContent.replace(/-\.(?!-)[ \t]*([^"\s][^"\n]*?)[ \t]*\.->/g, '-. "$1" .->')]);
const VERSO = /^(\s*(?:flowchart|graph)\s+)(?:LR|RL|TB|TD|BT)\b/;
let giro = 0;
const rendi = async (testo) => {
  const { svg } = await mermaid.render(`d${++giro}`, testo);
  const c = document.createElement("div"); c.innerHTML = svg;
  const s = c.firstElementChild; attori(s); titoli(s);
  s.querySelectorAll("g.edgeLabels").forEach((g) => g.parentNode.append(g));
  // Etichette di una riga: un arrotondamento non deve mandare a capo l'ultima lettera.
  s.querySelectorAll("foreignObject").forEach((f) => { if (+f.getAttribute("height") < 30 && f.firstElementChild) f.firstElementChild.style.whiteSpace = "nowrap"; });
  const [, , w, h] = s.getAttribute("viewBox").split(" ").map(Number);
  s.style.maxWidth = `${w}px`;
  s.style.minWidth = `${Math.round(w * 0.68)}px`; // sotto questa scala si scorre, il testo resta leggibile
  return { s, w, h };
};
async function disegna() {
  mermaid.initialize({ startOnLoad: false, theme: "base", themeVariables: buio() ? scuri : chiari, fontFamily: "Fira Sans, sans-serif",
    flowchart: { curve: "basis", padding: 14, nodeSpacing: 44, rankSpacing: 56, wrappingWidth: 210 } });
  for (const [n, originale] of nodi) {
    const largo = n.clientWidth - 40, base = tinte(originale);
    try {
      let testo = /^\s*(flowchart|graph)\b/.test(base) ? conOggetti(base) : base, r;
      try { r = await rendi(testo); } catch { r = await rendi(testo = base); }
      // Uno schema troppo largo diventerebbe illeggibile: si provano gli altri orientamenti.
      if (testo !== base || /^\s*(flowchart|graph)\b/.test(base)) {
        const scala = (x) => Math.min(1, largo / x.w), voto = (x) => scala(x) * Math.min(1, 1000 / (x.h * scala(x))) ** 0.4;
        if (scala(r) < 0.8) {
          let meglio = r;
          for (const [fuori, dentro] of [["TB", "$1"], ["TB", "TB"], ["LR", "TB"]]) {
            const v = await rendi(testo.replace(VERSO, `$1${fuori}`).replace(/^(\s*direction\s+)(\w+)/gm, dentro === "TB" ? "$1TB" : "$&"));
            if (voto(v) > voto(meglio)) meglio = v;
          }
          if (voto(meglio) > voto(r) * 1.12) r = meglio;
        }
      }
      n.replaceChildren(r.s); n.dataset.processed = "true";
    } catch (e) { console.error("diagramma", e); n.textContent = originale; n.dataset.processed = "true"; }
  }
}
await document.fonts.ready;
disegna();
addEventListener("tema", disegna);
