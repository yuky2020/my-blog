(() => {
  const _ = (it, en) => (document.documentElement.lang === "en" ? en : it);
  const $ = (s) => document.querySelector(s), radice = document.documentElement;
  $("#tema").onclick = () => {
    const t = radice.dataset.tema === "dark" ? "light" : "dark";
    radice.dataset.tema = t;
    try { localStorage.setItem("tema", t); } catch (e) {}
    dispatchEvent(new Event("tema"));
  };
  const apri = $("#apri"), menu = $("#menu");
  const chiudi = () => { menu.classList.remove("aperto"); apri.setAttribute("aria-expanded", "false"); };
  apri.onclick = () => apri.setAttribute("aria-expanded", String(menu.classList.toggle("aperto")));
  menu.addEventListener("click", chiudi);
  addEventListener("keydown", (e) => { if (e.key === "Escape") chiudi(); });

  // L'indice parte chiuso sugli schermi stretti e segue la lettura su quelli larghi.
  const indice = $(".indice");
  if (indice) {
    if (!matchMedia("(min-width: 1080px)").matches) indice.open = false;
    const voci = new Map([...indice.querySelectorAll("a")].map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
    const oss = new IntersectionObserver((e) => e.forEach((x) => {
      if (!x.isIntersecting) return;
      voci.forEach((a) => a.classList.remove("qui"));
      voci.get(x.target.id)?.classList.add("qui");
    }), { rootMargin: "-10% 0px -75% 0px" });
    voci.forEach((_, id) => { const t = document.getElementById(id); if (t) oss.observe(t); });
  }

  document.querySelectorAll(".testo .highlight, .testo > pre:not(.mermaid)").forEach((b) => {
    if (!navigator.clipboard) return;
    const c = document.createElement("button");
    c.type = "button"; c.className = "copia"; c.textContent = _("Copia", "Copy");
    c.onclick = async () => {
      await navigator.clipboard.writeText((b.querySelector("td:last-child code") || b.querySelector("code") || b).innerText);
      c.textContent = _("Copiato", "Copied"); setTimeout(() => (c.textContent = _("Copia", "Copy")), 1500);
    };
    b.append(c);
  });
  document.querySelectorAll(".testo table").forEach((t) => {
    if (t.closest(".highlight")) return;
    const d = document.createElement("div"); d.className = "scorri"; t.before(d); d.append(t);
  });

  // Capitoli letti: restano solo in questo browser.
  const leggi = () => { try { return JSON.parse(localStorage.getItem("letti")) || []; } catch (e) { return []; } };
  const vicini = $("#vicini");
  if (vicini) new IntersectionObserver((e, o) => {
    if (!e.some((x) => x.isIntersecting)) return;
    o.disconnect();
    try { localStorage.setItem("letti", JSON.stringify([...new Set([...leggi(), location.pathname])])); } catch (e) {}
  }).observe(vicini);
  const riprendi = $("#riprendi");
  if (riprendi) {
    const letti = new Set(leggi()), cap = JSON.parse(riprendi.dataset.capitoli), fatti = cap.filter((u) => letti.has(u)).length;
    document.querySelectorAll(".testo a").forEach((a) => { if (letti.has(a.pathname) && cap.includes(a.pathname)) a.classList.add("letto"); });
    if (fatti) {
      const n = cap.findIndex((u) => !letti.has(u)), l = $("#letti");
      l.hidden = false; l.textContent = `${fatti} ${_("di", "of")} ${cap.length} ${_("letti", "read")}`;
      if (n >= 0) { riprendi.href = cap[n]; riprendi.textContent = `${_("Riprendi dal capitolo", "Resume from chapter")} ${n + 1}`; } else riprendi.textContent = _("Rileggi dal capitolo 1", "Read again from chapter 1");
    }
  }

  // Disqus carica solo su richiesta.
  const com = $("#commenti");
  if (com) com.onclick = () => {
    const s = document.createElement("script");
    s.src = `https://${com.dataset.disqus}.disqus.com/embed.js`;
    s.dataset.timestamp = Date.now(); document.body.append(s); com.remove();
  };

  const modulo = $("#cerca");
  if (modulo) {
    const campo = modulo.keyword, lista = $("#risultati"), esito = $("#esito");
    const piatto = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    let dati;
    const carica = () => (dati ||= fetch(modulo.dataset.json).then((r) => r.json()).then((v) =>
      v.map((p) => ({ ...p, T: piatto(p.t), S: piatto(p.s + " " + p.k), C: piatto(p.c) }))));
    const cerca = async () => {
      const q = campo.value.trim(), parole = piatto(q).split(/\s+/).filter(Boolean);
      history.replaceState(null, "", q ? "?keyword=" + encodeURIComponent(q) : location.pathname);
      if (!parole.length) { lista.replaceChildren(); esito.textContent = ""; return; }
      let v;
      try { v = await carica(); } catch (e) { dati = null; esito.textContent = _("Ricerca non disponibile. Riprova tra poco.", "Search is not available. Try again soon."); return; }
      if (campo.value.trim() !== q) return;
      const r = v.map((p) => {
        let n = 0;
        for (const w of parole) { const k = p.T.includes(w) ? 10 : p.S.includes(w) ? 4 : p.C.includes(w) ? 1 : 0; if (!k) return null; n += k; }
        return [n, p];
      }).filter(Boolean).sort((a, b) => b[0] - a[0]);
      esito.textContent = r.length ? `${r.length} ${r.length === 1 ? _("articolo", "article") : _("articoli", "articles")}${r.length > 40 ? _(", ecco i primi 40", ", here are the first 40") : ""}` : _(`Nessun articolo per “${q}”. Prova con una parola sola.`, `No articles for “${q}”. Try a single word.`);
      lista.replaceChildren(...r.slice(0, 40).map(([, p]) => {
        const li = document.createElement("li"), a = document.createElement("a"); li.className = "riga"; a.href = p.u;
        for (const [tag, cls, txt] of [["time", "", p.d], ["span", "riga-titolo", p.t], ["span", "riga-area", p.a]]) {
          const e = document.createElement(tag); e.className = cls; e.textContent = txt; a.append(e);
        }
        li.append(a); return li;
      }));
    };
    let timer;
    campo.oninput = () => { clearTimeout(timer); timer = setTimeout(cerca, 120); };
    modulo.onsubmit = (e) => { e.preventDefault(); cerca(); };
    campo.value = new URLSearchParams(location.search).get("keyword") || "";
    if (campo.value) cerca();
  }
})();
