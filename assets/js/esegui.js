// Aggiunge _("Esegui", "Run") ai blocchi Python delle pagine con `esegui: true`.
(() => {
  const _ = (it, en) => (document.documentElement.lang === "en" ? en : it);
  const worker = document.currentScript.dataset.worker;
  document.querySelectorAll(".testo code.language-python").forEach((codice) => {
    const blocco = codice.closest(".highlight"), originale = codice.innerHTML;
    const crea = (tag, cls, txt) => { const e = document.createElement(tag); e.className = cls; if (txt) e.textContent = txt; if (tag === "button") e.type = "button"; return e; };
    const barra = crea("div", "esegui"), vai = crea("button", "bottone pieno", _("Esegui", "Run")), modifica = crea("button", "bottone", _("Modifica", "Edit")),
      nota = crea("span", "esegui-nota", _("Gira nel tuo browser. La prima volta scarica circa 6 MB.", "Runs in your browser. The first time it downloads about 6 MB.")), uscita = crea("pre", "esegui-uscita");
    uscita.hidden = true; uscita.tabIndex = 0; uscita.setAttribute("aria-label", _("Risultato", "Output")); nota.setAttribute("role", "status");
    barra.append(vai, modifica, nota); blocco.after(barra, uscita);
    let w, attivo = false, pronto = false;
    // textContent e non innerText: con le righe evidenziate, innerText le raddoppia.
    const testo = () => { const c = codice.cloneNode(true); c.querySelectorAll("br").forEach((b) => b.replaceWith("\n")); return c.textContent; };
    const finito = (testo) => { attivo = false; vai.textContent = _("Esegui", "Run"); nota.textContent = testo; };
    const chiudi = (testo) => { w?.terminate(); w = null; pronto = false; finito(testo); };
    const scrivi = (t) => { if (uscita.textContent.length < 60000) uscita.append(t); };
    const avvia = () => {
      w = new Worker(worker, { type: "module" });
      w.onerror = () => chiudi(_("Python non si è caricato. Riprova, o usa il codice sul tuo computer.", "Python did not load. Try again, or run the code on your computer."));
      w.onmessage = ({ data: { tipo, testo } }) => {
        if (tipo === "pronto") { pronto = true; if (attivo) nota.textContent = _("In esecuzione…", "Running…"); }
        else if (tipo === "testo") scrivi(testo);
        else if (tipo === "errore") { scrivi(testo); finito(_("Python ha trovato un errore.", "Python hit an error.")); }
        else if (tipo === "guasto") chiudi(_("Python non si è caricato. Riprova, o usa il codice sul tuo computer.", "Python did not load. Try again, or run the code on your computer."));
        else finito(_("Finito.", "Done."));
      };
    };
    vai.onclick = () => {
      if (attivo) return chiudi(_("Fermato.", "Stopped."));
      if (!w) avvia();
      attivo = true; vai.textContent = _("Ferma", "Stop"); uscita.hidden = false; uscita.textContent = "";
      nota.textContent = pronto ? _("In esecuzione…", "Running…") : _("Scarico Python…", "Downloading Python…");
      w.postMessage(testo().replace(/\u00a0/g, " "));
    };
    modifica.onclick = () => {
      if (codice.isContentEditable) {
        codice.contentEditable = "false"; codice.innerHTML = originale; modifica.textContent = _("Modifica", "Edit"); nota.textContent = _("Codice originale.", "Original code."); return;
      }
      codice.contentEditable = "plaintext-only"; codice.spellcheck = false; codice.setAttribute("aria-label", _("Codice Python modificabile", "Editable Python code"));
      modifica.textContent = _("Ripristina", "Reset"); nota.textContent = _("Cambia il codice, poi premi Esegui.", "Change the code, then press Run."); codice.focus();
    };
  });
})();
