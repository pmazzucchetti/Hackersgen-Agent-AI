// La pagina del playground: la chat a sinistra, a destra "chi parla con chi".
// Ogni dato arriva dal programma Python ed entra nella pagina come testo (textContent), mai come HTML:
// così un testo scritto dal modello o letto da un documento non può diventare codice nella pagina.

const DATI = JSON.parse(document.getElementById("dati").textContent);  // nome, modello e passi dell'avvio
const ORDINE = ["tu", "ada", "modello", "documenti", "scuola"];  // l'ordine delle corsie, da sinistra
const SPIEGA_RUOLI = {system: "system", user: "user", assistant: "assistant", tool: "tool"};
const ETICHETTE_DETTAGLIO = {
  avvio: "Come parte il server: il token sta nel suo ambiente, non nella richiesta",
  richiesta: "Richiesta JSON-RPC al server", risposta: "Risposta del server", strumenti: "Strumenti dichiarati dal server",
  testi: "Testi trasformati in numeri", primi_numeri: "I primi numeri (sono centinaia)",
  argomenti: "Argomenti", risultato: "Risultato",
};
const OGNI_QUANTO = 300;  // millisecondi fra una lettura e l'altra della traccia, mentre si aspetta la risposta

// Icone a linee disegnate per questa pagina (24x24, solo contorno): testo fisso, mai costruito dai dati.
const ICONE = {
  tu: '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c.6-3.6 3.4-6 7-6s6.4 2.4 7 6"/>',
  ada: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 10l3 2.5L7 15M12 15h5"/>',
  modello: '<rect x="7" y="7" width="10" height="10" rx="1.5"/><path d="M10 7V4M14 7V4M10 20v-3M14 20v-3M7 10H4M7 14H4M20 10h-3M20 14h-3"/>',
  documenti: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
  scuola: '<rect x="4" y="4" width="16" height="6" rx="1.5"/><rect x="4" y="14" width="16" height="6" rx="1.5"/><path d="M8 7h.01M8 17h.01M12 7h4M12 17h4"/>',
  messaggi: '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
  json: '<path d="M9 4c-2 0-3 1-3 3v2c0 1.5-.8 3-2 3 1.2 0 2 1.5 2 3v2c0 2 1 3 3 3M15 4c2 0 3 1 3 3v2c0 1.5.8 3 2 3-1.2 0-2 1.5-2 3v2c0 2-1 3-3 3"/>',
  esegui: '<path d="M8 5l11 7-11 7z"/>',
  ritorno: '<path d="M20 5v6a3 3 0 0 1-3 3H5"/><path d="M9 10l-4 4 4 4"/>',
  errore: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
  testo: '<path d="M4 6h16M4 11h16M4 16h10"/>',
  numeri: '<path d="M5 9h14M5 15h14M10 4L8 20M16 4l-2 16"/>',
  codice: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14"/>',
  traccia: '<circle cx="5" cy="12" r="2"/><circle cx="19" cy="12" r="2"/><path d="M7 12h3l2-5 2 10 2-5h1"/>',
  azioni: '<path d="M10 6h10M10 12h10M10 18h10M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"/>',
  durata: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9 2h6"/>',
  giri: '<path d="M20 12a8 8 0 1 1-2.4-5.7L20 8.5"/><path d="M20 3.5v5h-5"/>',
  avviso: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.01"/>',
  invia: '<path d="M5 12h14M13 6l6 6-6 6"/>',
};

// Lo stato della pagina: le domande fatte, le righe già animate (per non ripetere l'animazione) e le corsie già viste
// Anche quali dettagli sono aperti: la traccia si ridisegna spesso, e quello che era aperto deve restarlo
const stato = {turni: [], registro: [], visti: new Set(), corsieViste: new Set(), aperti: new Set(), avvioAperto: false};
const chat = document.getElementById("chat"), traccia = document.getElementById("traccia");

// --- funzioni di servizio ----------------------------------------------------------------------

function el(tag, classe, testo) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (testo !== undefined && testo !== null) e.textContent = testo;  // sempre testo, mai HTML
  return e;
}
function icona(nome, classe) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icona" + (classe ? " " + classe : ""));
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = ICONE[nome];  // markup fisso, dall'elenco ICONE qui sopra
  return svg;
}
function testoConGrassetto(padre, testo) {  // il modello scrive **grassetto**: si mostra, sempre con nodi di testo
  String(testo).split("**").forEach((pezzo, i) => padre.appendChild(i % 2 ? el("strong", null, pezzo) : document.createTextNode(pezzo)));
}
// Il modello risponde in Markdown: si rendono titoli, elenchi, righe orizzontali, tabelle e grassetto,
// sempre costruendo elementi e nodi di testo, mai interpretando il testo come HTML.
function markdown(padre, testo) {
  String(testo).split("\n").forEach((riga) => {
    const t = riga.trim();
    let titolo, punto;
    if (/^-{3,}$|^\*{3,}$/.test(t)) return padre.appendChild(el("hr"));
    if ((titolo = t.match(/^#{1,6}\s+(.*)$/))) {
      const h = el("div", "md-titolo"); testoConGrassetto(h, titolo[1]); return padre.appendChild(h);
    }
    if (/^\|.*\|$/.test(t)) {  // una riga di tabella: le celle separate da |, la riga di soli trattini si salta
      if (/^\|[\s|:-]+\|$/.test(t)) return;
      const r = el("div", "md-tabella");
      t.slice(1, -1).split("|").forEach((cella) => { const c = el("span"); testoConGrassetto(c, cella.trim()); r.appendChild(c); });
      return padre.appendChild(r);
    }
    if ((punto = riga.match(/^(\s*)(?:[-*•]|\d+[.)])\s+(.*)$/))) {
      const li = el("div", "md-punto");
      li.style.setProperty("--rientro", Math.min(3, Math.floor(punto[1].length / 2)));
      testoConGrassetto(li, punto[2]); return padre.appendChild(li);
    }
    const p = el("div", t ? "md-riga" : "md-vuota"); testoConGrassetto(p, riga); padre.appendChild(p);
  });
}
function ms(v) {  // una durata leggibile: "450 ms" oppure "6,1 s"
  if (v === null || v === undefined) return "";
  return v < 1000 ? v + " ms" : (v / 1000).toFixed(1).replace(".", ",") + " s";
}
function numero(v) { return Number(v).toLocaleString("it-IT"); }  // 1234 → "1.234"
function json(v) { return typeof v === "string" ? v : JSON.stringify(v, null, 2); }
function corto(v, n = 70) {  // il testo su una riga sola, tagliato a n caratteri
  if (v === undefined || v === null) return "";
  const t = (typeof v === "string" ? v : JSON.stringify(v)).replace(/\s+/g, " ");
  return t.length > n ? t.slice(0, n - 1) + "…" : t;
}
function fine(spans) { return Math.max(0, ...spans.map((s) => s.inizio + (s.durata || 0))); }
function inCorso(s) { return s.stato === "in_corso"; }
function quanti(n, uno, tanti) { return `${n} ${n === 1 ? uno : tanti}`; }  // 1 messaggio, 2 messaggi

// --- dagli span (i passi registrati da traccia.py) alle corsie e alle frecce ------------------

function corsie(spans) {
  const tipi = new Set(spans.map((s) => s.tipo));
  const conStrumenti = spans.some((s) => (s.tipo === "modello" && s.dettaglio.input.tools.length) || s.nome === "tools/list");
  const senzaNome = DATI.nome === "Modello";  // un programma che non ha ancora dato un nome all'assistente
  const tutte = {
    tu: {titolo: "Tu", sotto: "la chat"},
    ada: {titolo: senzaNome ? "Il nostro programma" : DATI.nome,
          sotto: conStrumenti ? "il nostro agent" : senzaNome ? "il nostro codice" : "il nostro programma"},
    modello: {titolo: "Modello", sotto: DATI.modello, mono: true},
    documenti: {titolo: "Documenti", sotto: "ricerca (RAG)"},
    scuola: {titolo: "Scuola", sotto: "server MCP"},
  };
  // Tu, il programma e il modello ci sono sempre; documenti e scuola solo se il programma li usa
  const servono = (id) => ["tu", "ada", "modello"].includes(id) || (id === "documenti" && tipi.has("embedding"))
                          || (id === "scuola" && tipi.has("mcp"));
  return ORDINE.filter(servono).map((id) => ({id, ...tutte[id]}));
}

function frecceDelModello(s, giro) {
  const ingresso = s.dettaglio.input;
  const strumenti = ingresso.tools.length ? " + " + quanti(ingresso.tools.length, "strumento", "strumenti") : "";
  const tokenIn = s.token ? ` · ${numero(s.token.in)} token in ingresso` : "";
  const andata = {da: "ada", a: "modello", giro, span: s, icona: "messaggi", frase: quanti(ingresso.messages.length, "messaggio", "messaggi") + strumenti,
                  tecnico: "tutta la chat" + tokenIn};
  if (inCorso(s)) return [andata, {da: "modello", a: "ada", span: s, attesa: true, frase: "sta scrivendo…", tecnico: ""}];
  if (s.stato === "errore") return [andata, {da: "modello", a: "ada", span: s, durata: s.durata, errore: true, icona: "errore",
                                             frase: "la chiamata non è riuscita", tecnico: ""}];
  const uscita = s.dettaglio.output, chiamate = uscita.tool_calls || [];
  const tokenOut = s.token ? `${numero(s.token.out)} token in uscita · ` : "";
  const ritorno = chiamate.length
    ? {icona: "json", frase: "usa " + chiamate.map((c) => c.function.name).join(", "),
       tecnico: tokenOut + chiamate.map((c) => c.function.name + " " + corto(c.function.arguments, 50)).join(" · ")}
    : {icona: "testo", frase: "risponde", tecnico: tokenOut + "“" + corto(uscita.content || "", 60) + "”"};
  return [andata, {da: "modello", a: "ada", span: s, durata: s.durata, ...ritorno}];
}

function frecceDellaScuola(s) {
  if (s.nome === "tools/list") {
    const [quanti, nomi] = s.sotto.split(": ");
    const andata = {da: "ada", a: "scuola", span: s, icona: "json", frase: "quali strumenti hai?", tecnico: "tools/list"};
    if (inCorso(s)) return [andata, {da: "scuola", a: "ada", span: s, attesa: true, frase: "in attesa…", tecnico: ""}];
    return [andata, {da: "scuola", a: "ada", span: s, durata: s.durata, icona: "ritorno", frase: quanti, tecnico: nomi || ""}];
  }
  const params = s.dettaglio.richiesta.params, risposta = s.dettaglio.risposta;
  const andata = {da: "ada", a: "scuola", span: s, icona: "esegui", frase: "esegue " + params.name, tecnico: corto(params.arguments, 60)};
  if (inCorso(s)) return [andata, {da: "scuola", a: "ada", span: s, attesa: true, frase: "in attesa…", tecnico: ""}];
  const errore = s.errore && risposta && risposta.errore;
  return [andata, {da: "scuola", a: "ada", span: s, durata: s.durata, errore: s.errore || s.stato === "errore",
                   icona: s.errore ? "errore" : "ritorno", frase: errore ? "rifiutato: " + errore : "risultato",
                   tecnico: corto(risposta, 60)}];
}

function frecceDeiDocumenti(s) {
  const testi = s.dettaglio.testi || [];
  const quanti = parseInt(s.nome.replace(/\D+/g, " "), 10) || testi.length;
  const frase = quanti === 1 ? "trasforma in numeri: “" + corto(testi[0] || "", 40) + "”" : `trasforma in numeri ${quanti} paragrafi`;
  const andata = {da: "ada", a: "documenti", span: s, icona: "testo", frase, tecnico: "embeddings.create"};
  if (inCorso(s)) return [andata, {da: "documenti", a: "ada", span: s, attesa: true, frase: "in attesa…", tecnico: ""}];
  const classifica = s.dettaglio.classifica;
  const primo = classifica && classifica[0];
  return [andata, {da: "documenti", a: "ada", span: s, durata: s.durata, icona: "numeri",
                   frase: primo ? `più vicino: ${primo.titolo} (${primo.somiglianza.toFixed(2).replace(".", ",")})` : s.sotto,
                   tecnico: (primo ? s.sotto + " · " : "")
                            + "[" + (s.dettaglio.primi_numeri || []).slice(0, 3).map((x) => x.toFixed(3)).join(", ") + ", …]"}];
}

function frecceDelCodice(s) {
  const negato = s.dettaglio && s.dettaglio.negato;  // bloccato da permessi.json o da te: non è mai partito
  if (negato) return [{da: "ada", a: "ada", span: s, errore: true, durata: s.durata, stimata: s.durata_stimata,
                       icona: "errore", frase: `${s.nome} non eseguito: permesso negato`, tecnico: corto(negato, 60)}];
  const risultato = s.dettaglio && s.dettaglio.risultato;
  const quanti = Array.isArray(risultato) ? `: ${risultato.length} risultati` : "";
  return [{da: "ada", a: "ada", span: s, errore: s.errore, durata: s.durata, stimata: s.durata_stimata,
           icona: s.errore ? "errore" : "codice", frase: `esegue ${s.nome} nel suo codice${quanti}`, tecnico: corto(s.sotto, 60)}];
}

function frecce(spans) {
  let giro = 0;
  return spans.flatMap((s) => {
    if (s.tipo === "modello") return frecceDelModello(s, ++giro);
    if (s.tipo === "mcp") return frecceDellaScuola(s);
    if (s.tipo === "embedding") return frecceDeiDocumenti(s);
    return frecceDelCodice(s);
  });
}

function riassunto(spans) {  // i numeri di una domanda: giri del modello, strumenti, token, errori, durata
  return {giri: spans.filter((s) => s.tipo === "modello").length,
          strumenti: spans.filter((s) => s.tipo === "strumento" || (s.tipo === "mcp" && s.nome !== "tools/list")).length,
          tokenIn: spans.reduce((t, s) => t + (s.token ? s.token.in : 0), 0),
          tokenOut: spans.reduce((t, s) => t + (s.token ? s.token.out : 0), 0),
          errori: spans.filter((s) => s.errore || s.stato === "errore").length, durata: fine(spans)};
}

// --- il disegno della traccia ------------------------------------------------------------------

function mostraTestate(lista) {
  const box = document.getElementById("testate");
  box.textContent = "";
  box.style.setProperty("--n", lista.length);
  lista.forEach((c) => {
    const d = el("div", "corsia" + (stato.corsieViste.has(c.id) ? "" : " nuova"));
    d.style.setProperty("--c", `var(--${c.id})`);
    d.appendChild(icona(c.id, "di-corsia"));
    d.appendChild(el("b", "", c.titolo));
    d.appendChild(el("small", c.mono ? "mono" : "", c.sotto));
    box.appendChild(d);
    stato.corsieViste.add(c.id);
  });
}

function campo(lista) {  // la riga vuota con una linea tratteggiata ("linea della vita") per ogni corsia
  const c = el("div", "campo");
  c.style.setProperty("--n", lista.length);
  lista.forEach((_, i) => {
    const v = el("div", "vita"); v.style.left = `${((i + 0.5) / lista.length) * 100}%`; c.appendChild(v);
  });
  return c;
}

function disegnaFreccia(f, lista) {
  const n = lista.length, da = lista.findIndex((c) => c.id === f.da), a = lista.findIndex((c) => c.id === f.a);
  const colore = f.da === "ada" || f.da === "tu" ? f.a : f.da;  // la freccia prende il colore dell'altra corsia
  if (da === a) {  // una funzione eseguita dal codice del programma: una freccia che torna nella stessa corsia
    const anello = el("div", "anello" + (f.errore ? " errore" : ""));
    anello.style.left = `${((da + 0.5) / n) * 100}%`;
    anello.style.width = `${100 / n}%`;
    anello.appendChild(el("div", "giro-su-se"));
    const fraseAnello = el("div", "frase");
    fraseAnello.appendChild(icona(f.icona));
    fraseAnello.appendChild(document.createTextNode(f.frase));
    anello.appendChild(fraseAnello);
    anello.appendChild(el("div", "tecnico", f.tecnico));
    return anello;
  }
  const freccia = el("div", "freccia" + (a < da ? " indietro" : "") + (Math.abs(a - da) > 1 ? " larga" : "") + (f.errore ? " errore" : "") + (f.attesa ? " attesa" : ""));
  freccia.style.setProperty("--c", `var(--${colore === "ada" ? "ada" : colore})`);
  freccia.style.left = `${((Math.min(da, a) + 0.5) / n) * 100}%`;
  freccia.style.width = `${(Math.abs(a - da) / n) * 100}%`;
  const frase = el("div", "frase"), testo = el("span");  // lo sfondo del testo copre le linee tratteggiate dietro
  if (f.icona) testo.appendChild(icona(f.icona));
  testo.appendChild(document.createTextNode(f.frase));
  frase.appendChild(testo);
  freccia.appendChild(frase);
  const linea = el("div", "linea");
  if (f.attesa) linea.appendChild(el("span", "punto"));  // il punto che corre lungo la freccia mentre si aspetta
  freccia.appendChild(linea);
  if (f.tecnico) { const tecnico = el("div", "tecnico"); tecnico.appendChild(el("span", "", f.tecnico)); freccia.appendChild(tecnico); }
  return freccia;
}

function mostraRiga(f, lista, chiave, i, dove) {
  const riga = el("div", "riga" + (stato.visti.has(chiave) ? "" : " nuova") + (f.giro > 1 ? " nuovo-giro" : ""));
  riga.style.setProperty("--i", i);
  stato.visti.add(chiave);
  const c = campo(lista);
  if (f.giro) c.appendChild(el("span", "giro", "giro " + f.giro));  // nella colonna "Tu", vuota durante i giri
  c.appendChild(disegnaFreccia(f, lista));
  riga.appendChild(c);
  riga.appendChild(el("div", "durata" + (f.durata > 2000 ? " lunga" : ""), (f.stimata ? "≈ " : "") + ms(f.durata)));
  dove.appendChild(riga);
  if (!f.span) return;
  const parte = f.da === "modello" ? "ritorno" : "andata";  // per le frecce del modello: quale dei due dettagli
  if (stato.aperti.has(chiave)) riga.after(dettaglio(f.span, parte));  // era aperto prima di ridisegnare
  riga.addEventListener("click", () => {
    const aperto = riga.nextElementSibling;
    if (aperto && aperto.classList.contains("dettaglio")) {
      stato.aperti.delete(chiave);
      return aperto.remove();
    }
    stato.aperti.add(chiave);
    riga.after(dettaglio(f.span, parte));
  });
}

function mostraTurno(turno, indice, lista) {
  const box = el("div", "turno");
  box.id = "turno-" + indice;
  const r = riassunto(turno.passi);
  const testa = el("div", "titolo-turno");
  const domanda = el("b"); domanda.appendChild(icona("tu")); domanda.appendChild(document.createTextNode(turno.domanda));
  testa.appendChild(domanda);
  testa.appendChild(el("span", "", turno.risposta === null ? "in corso…" : ms(r.durata)));
  box.appendChild(testa);
  const righe = [{da: "tu", a: "ada", icona: "messaggi", frase: corto(turno.domanda, 60), tecnico: "la domanda"},
                 ...frecce(turno.passi)];
  // Prima che arrivi il primo passo: il programma sta preparando la chiamata
  if (turno.risposta === null && !turno.passi.length) righe.push({da: "ada", a: "modello", frase: "prepara la chiamata…", tecnico: "", attesa: true});
  if (turno.risposta !== null) righe.push({da: "ada", a: "tu", icona: "ritorno", frase: "la risposta", durata: r.durata,
                                           tecnico: `${quanti(r.giri, "giro", "giri")} del modello · ${quanti(r.strumenti, "strumento", "strumenti")}`});
  righe.forEach((f, i) => mostraRiga(f, lista, `${indice}-${i}-${f.attesa ? "a" : ""}`, i, box));
  return box;
}

function mostraTraccia() {
  const tutti = DATI.avvio.concat(...stato.turni.map((t) => t.passi));
  const lista = corsie(tutti);
  mostraTestate(lista);
  document.getElementById("alternative").classList.add("nascosto");  // il pezzo sotto il mouse sta per sparire
  traccia.textContent = "";
  if (DATI.avvio.length) {
    const blocco = el("details", "avvio");
    blocco.open = stato.avvioAperto;
    blocco.addEventListener("toggle", () => { stato.avvioAperto = blocco.open; });
    const passi = DATI.avvio.length === 1 ? "1 passo" : `${DATI.avvio.length} passi`;
    blocco.appendChild(el("summary", "", `All'avvio del programma, prima della prima domanda · ${passi}`));
    frecce(DATI.avvio).forEach((f, i) => mostraRiga(f, lista, "avvio-" + i, i, blocco));
    traccia.appendChild(blocco);
  }
  stato.turni.forEach((t, i) => traccia.appendChild(mostraTurno(t, i, lista)));
}

// --- il grafico dei token per domanda -----------------------------------------------------------

function mostraGrafico() {
  const box = document.getElementById("grafico");
  const colonne = stato.turni.map((t, i) => ({i, ...riassunto(t.passi)})).filter((c) => c.tokenIn || c.tokenOut);
  box.classList.toggle("nascosto", !colonne.length);
  box.textContent = "";
  if (!colonne.length) return;
  const testa = el("div", "testa-grafico");
  testa.appendChild(el("span", "", "Token per domanda"));
  const legenda = el("span", "legenda");
  legenda.appendChild(el("i", "in")); legenda.appendChild(document.createTextNode("in ingresso: tutto quello che mandiamo"));
  legenda.appendChild(el("i", "out")); legenda.appendChild(document.createTextNode("in uscita: quello che scrive"));
  testa.appendChild(legenda);
  box.appendChild(testa);
  const massimo = Math.max(...colonne.map((c) => Math.max(c.tokenIn, c.tokenOut)));
  const barre = el("div", "barre");
  colonne.slice(-12).forEach((c) => {  // le ultime 12 domande: oltre non si leggerebbero
    const gruppo = el("button", "gruppo");
    gruppo.title = "Vai alla traccia di questa domanda";
    gruppo.addEventListener("click", () => vaiAlTurno(c.i));
    [["in", c.tokenIn], ["out", c.tokenOut]].forEach(([tipo, valore]) => {
      const colonna = el("div", "colonna " + tipo);
      colonna.appendChild(el("small", "", numero(valore)));
      const barra = el("div", "barra");
      barra.style.height = `${Math.max(2, (valore / massimo) * 100)}%`;
      colonna.appendChild(barra);
      gruppo.appendChild(colonna);
    });
    gruppo.appendChild(el("span", "etichetta", `domanda ${c.i + 1}`));
    barre.appendChild(gruppo);
  });
  box.appendChild(barre);
}

// --- il dettaglio di una freccia ---------------------------------------------------------------

function contenuto(testo, mono) {
  const box = el("div");
  const c = el("div", "contenuto" + (mono ? " mono" : ""), testo);
  box.appendChild(c);
  if (testo.length > 320) {
    const altro = el("button", "altro", "mostra tutto");
    altro.addEventListener("click", (e) => {
      e.stopPropagation(); c.classList.toggle("tutto");
      altro.textContent = c.classList.contains("tutto") ? "mostra meno" : "mostra tutto";
    });
    box.appendChild(altro);
  }
  return box;
}

function messaggio(m) {
  const riga = el("div", "messaggio");
  riga.appendChild(el("span", "ruolo " + (SPIEGA_RUOLI[m.role] || ""), m.role));
  if (m.tool_calls && m.tool_calls.length) {
    riga.appendChild(contenuto(m.tool_calls.map((c) => `chiede: ${c.function.name} ${c.function.arguments}`).join("\n"), true));
  } else {
    riga.appendChild(contenuto(String(m.content ?? ""), m.role === "tool"));
  }
  return riga;
}

function percento(p) { return (p * 100).toFixed(p >= 0.995 || p < 0.01 ? 0 : 1).replace(".", ",") + "%"; }

function mostraAlternative(pezzo, token) {  // il riquadro con le 5 scelte più probabili per quel punto del testo
  const fuori = document.getElementById("alternative");
  fuori.textContent = "";
  fuori.appendChild(el("h5", "", "Al posto di questo pezzo poteva scrivere:"));
  token.alternative.forEach((a) => {
    const riga = el("div", "alternativa" + (a.token === token.token ? " scelta" : ""));
    riga.appendChild(el("code", "", JSON.stringify(a.token)));  // tra virgolette: si vedono anche spazi e a capo
    const barra = el("span", "barra"); barra.style.width = `${a.p * 100}%`; riga.appendChild(barra);
    riga.appendChild(el("b", "", percento(a.p)));
    fuori.appendChild(riga);
  });
  const r = pezzo.getBoundingClientRect();
  fuori.style.left = `${Math.min(r.left, innerWidth - 300)}px`;
  fuori.style.top = `${r.bottom + 6}px`;
  fuori.classList.remove("nascosto");
}

function probabilita(token) {
  const box = el("div", "probabilita");
  token.forEach((t) => {
    // Più il modello era incerto, più il pezzo è acceso: 1 - p è quanto ha "esitato"
    const pezzo = el("span", "token", t.token.replace(/\n/g, "↵\n"));
    pezzo.style.setProperty("--incerto", (1 - t.p).toFixed(3));
    pezzo.tabIndex = 0;
    const mostra = () => mostraAlternative(pezzo, t);
    const nascondi = () => document.getElementById("alternative").classList.add("nascosto");
    pezzo.addEventListener("mouseenter", mostra); pezzo.addEventListener("focus", mostra);
    pezzo.addEventListener("mouseleave", nascondi); pezzo.addEventListener("blur", nascondi);
    box.appendChild(pezzo);
  });
  return box;
}

// Le due frecce di un giro hanno due dettagli: all'andata cosa gli mandiamo, al ritorno cosa risponde
const SPIEGA_MODELLO = {
  andata: "Gli mandiamo TUTTA la conversazione: il modello non ricorda niente fra una chiamata e l'altra.",
  ritorno: "Risponde con del testo, oppure chiede di usare uno strumento scrivendo un JSON con nome e argomenti.",
};
const SEGNAPOSTO = new Set(["<|im_start|>", "<|im_end|>", "<|endoftext|>"]);

function tokenIngresso(pezzi) {  // il testo unico che riceve il modello, diviso nei suoi token
  const box = el("div", "tokenizzati");
  pezzi.forEach((t, i) => {
    const classe = SEGNAPOSTO.has(t) ? "speciale" : t === "" ? "parziale" : i % 2 ? "b" : "a";
    // "↵" mostra l'a capo; un token vuoto contiene solo una parte di un carattere (il resto è nel token dopo)
    const pezzo = el("span", "tin " + classe, t === "" ? "·" : t.replace(/\n/g, "↵\n"));
    pezzo.title = `token ${i + 1} di ${pezzi.length}`;  // title è testo semplice, non HTML
    box.appendChild(pezzo);
  });
  return box;
}

function dettaglioAndata(d, s) {
  const ingresso = s.dettaglio.input;
  const tokenIn = s.token ? ` · ${numero(s.token.in)} token in ingresso` : "";
  d.appendChild(el("h4", "", `Cosa gli mandiamo: ${quanti(ingresso.messages.length, "messaggio", "messaggi")}${tokenIn}`));
  ingresso.messages.forEach((m) => d.appendChild(messaggio(m)));
  d.appendChild(el("h4", "", "Strumenti offerti: " + (ingresso.tools.join(", ") || "nessuno")));
  const pezzi = s.dettaglio.token_ingresso;
  if (pezzi) {
    d.appendChild(el("h4", "", `Come arriva al modello: un testo unico, ${numero(pezzi.length)} token`));
    d.appendChild(el("p", "nota-piccola", "I messaggi diventano un solo testo, separato da segnaposto come <|im_start|>, e il "
                     + `tokenizzatore lo divide in token: ${numero(pezzi.length)}, gli stessi che conta Ollama. `
                     + "I colori alternati separano un token dal successivo."));
    d.appendChild(tokenIngresso(pezzi));
  }
  const grezzo = el("details");
  grezzo.appendChild(el("summary", "", "JSON della richiesta"));
  grezzo.appendChild(el("pre", "", json(ingresso)));
  d.appendChild(grezzo);
}

function dettaglioRitorno(d, s) {
  if (inCorso(s)) { d.appendChild(el("p", "", "In attesa della risposta del modello…")); return; }
  if (!s.dettaglio.output) return;
  d.appendChild(el("h4", "", "Cosa risponde" + (s.token ? ` · ${numero(s.token.out)} token in uscita` : "")));
  d.appendChild(messaggio(s.dettaglio.output));
  if (s.dettaglio.probabilita) {
    d.appendChild(el("h4", "", `Come ha scelto ogni pezzo: ${s.dettaglio.probabilita.length} token`));
    d.appendChild(el("p", "nota-piccola", "Il modello scrive un token alla volta, scegliendo fra i più probabili. "
                     + "Più un pezzo è acceso, meno era sicuro. Passaci sopra per vedere le alternative."));
    d.appendChild(probabilita(s.dettaglio.probabilita));
  }
  const grezzo = el("details");
  grezzo.appendChild(el("summary", "", "JSON della risposta"));
  grezzo.appendChild(el("pre", "", json(s.dettaglio.output)));
  d.appendChild(grezzo);
}

function classifica(righe) {  // la somiglianza di ogni paragrafo con la domanda, dal più vicino
  const box = el("div", "classifica");
  righe.forEach((r) => {
    const riga = el("div", "pezzo" + (r.passato ? " passato" : ""));
    const testa = el("button", "testa-pezzo");
    testa.appendChild(el("span", "titolo-pezzo", r.titolo));
    const fondo = el("span", "fondo"); const barra = el("span", "barra");
    barra.style.width = `${Math.max(0, r.somiglianza) * 100}%`;
    fondo.appendChild(barra); testa.appendChild(fondo);
    testa.appendChild(el("b", "", r.somiglianza.toFixed(2).replace(".", ",")));
    testa.appendChild(el("span", "chip-passato", r.passato ? "passato al modello" : ""));
    const testo = el("div", "testo-pezzo nascosto", r.testo);
    testa.addEventListener("click", () => testo.classList.toggle("nascosto"));
    riga.appendChild(testa); riga.appendChild(testo);
    box.appendChild(riga);
  });
  return box;
}

function dettaglio(s, parte) {
  const d = el("div", "dettaglio");
  d.addEventListener("click", (e) => e.stopPropagation());
  if (s.tipo === "modello") {
    d.appendChild(el("p", "", SPIEGA_MODELLO[parte]));
    if (parte === "andata") dettaglioAndata(d, s); else dettaglioRitorno(d, s);
    return d;
  }
  d.appendChild(el("p", "", s.spiega));
  if (s.dettaglio.classifica) {
    d.appendChild(el("h4", "", "Quanto ogni paragrafo somiglia alla domanda (da 0, niente in comune, a 1, la stessa cosa)"));
    d.appendChild(classifica(s.dettaglio.classifica));
  }
  Object.entries(s.dettaglio || {}).filter(([chiave]) => chiave !== "classifica").forEach(([chiave, valore]) => {
    d.appendChild(el("h4", "", ETICHETTE_DETTAGLIO[chiave] || chiave));
    d.appendChild(el("pre", "", json(valore)));
  });
  return d;
}

// --- numeri, azioni eseguite, chat --------------------------------------------------------------

function sale(b, valore, formato) {  // il numero "sale" fino al suo valore
  const passi = 18;
  let k = 0;
  const vai = () => { k += 1; b.textContent = formato(Math.round((valore * k) / passi)); if (k < passi) requestAnimationFrame(vai); };
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !valore) b.textContent = formato(valore);
  else vai();
}

function numeri(spans) {
  const r = riassunto(spans);
  const voci = [["Durata", r.durata, (v) => (v ? ms(v) : "–"), "durata"], ["Token in", r.tokenIn, numero, "messaggi"],
                ["Token out", r.tokenOut, numero, "testo"], ["Giri del modello", r.giri, String, "giri"],
                ["Strumenti", r.strumenti, String, "json"], ["Errori", r.errori, String, "avviso"]];
  const box = document.getElementById("numeri");
  box.textContent = "";
  voci.forEach(([etichetta, valore, formato, nome]) => {
    const d = el("div"), titolo = el("small");
    titolo.appendChild(icona(nome)); titolo.appendChild(document.createTextNode(etichetta)); d.appendChild(titolo);
    const b = el("b", nome === "avviso" && valore > 0 ? "rosso" : "");
    d.appendChild(b); box.appendChild(d);
    sale(b, valore, formato);
  });
}

function mostraAzioni(righe) {
  const corpo = document.getElementById("righe");
  corpo.textContent = "";
  document.getElementById("azioni-vuoto").classList.toggle("nascosto", righe.length > 0);
  document.getElementById("conta-azioni").textContent = righe.length ? String(righe.length) : "";
  righe.slice().reverse().forEach((r) => {
    const tr = el("tr");
    tr.appendChild(el("td", "ora", r.ora));
    tr.appendChild(el("td", "", r.utente_collegato));
    tr.appendChild(el("td", "mono", r.strumento));
    tr.appendChild(el("td", "mono", JSON.stringify(r.argomenti)));
    const esito = el("td"); esito.appendChild(el("span", "chip " + (r.esito === "eseguito" ? "si" : "no"), r.esito));
    tr.appendChild(esito); corpo.appendChild(tr);
  });
}

function scheda(nome) {
  document.querySelectorAll(".schede button").forEach((x) => x.classList.toggle("attiva", x.dataset.scheda === nome));
  document.getElementById("vista-traccia").classList.toggle("nascosto", nome !== "traccia");
  document.getElementById("vista-azioni").classList.toggle("nascosto", nome !== "azioni");
}

function vaiAlTurno(indice) {
  scheda("traccia");
  const box = document.getElementById("turno-" + indice);
  if (!box) return;
  box.scrollIntoView({behavior: "smooth", block: "start"});
  box.classList.add("lampeggia");
  setTimeout(() => box.classList.remove("lampeggia"), 1200);
}

function rispostaInChat(attesa, turno, indice) {
  attesa.lastChild.remove();
  const corpo = el("div", "md");
  markdown(corpo, turno.risposta);
  attesa.appendChild(corpo);
  const r = riassunto(turno.passi);
  if (!turno.passi.length) return;
  const token = r.tokenIn || r.tokenOut ? ` · ${numero(r.tokenIn)} → ${numero(r.tokenOut)} token` : "";
  const link = el("button", "riassunto",
                  `${quanti(r.giri, "giro", "giri")} · ${quanti(r.strumenti, "strumento", "strumenti")}${token} · ${ms(r.durata)}  →`);
  link.addEventListener("click", () => vaiAlTurno(indice));
  attesa.appendChild(link);
}

function inFondo(vista) { return vista.scrollHeight - vista.scrollTop - vista.clientHeight < 80; }

// --- la richiesta di permesso: il programma aspetta, il pop-up chiede, la risposta va su /conferma ---

let confermaAperta = null;  // l'azione mostrata nel pop-up, oppure null

function mostraConferma(azione) {
  if (azione === confermaAperta) return;
  confermaAperta = azione;
  document.getElementById("conferma-nome").textContent = DATI.nome;
  document.getElementById("conferma-azione").textContent = azione;  // textContent: è testo, mai HTML
  document.getElementById("conferma").classList.remove("nascosto");
  document.getElementById("nega").focus();  // nel dubbio, il tasto pronto è quello prudente
}

function chiudiConferma() {
  confermaAperta = null;
  document.getElementById("conferma").classList.add("nascosto");
}

async function rispondiConferma(risposta) {  // "si", "sempre" o "no"
  chiudiConferma();
  try {
    await fetch("/conferma", {method: "POST", headers: {"Content-Type": "application/json"},
                              body: JSON.stringify({risposta})});
  } catch (errore) {
    // se la risposta non arriva, il programma dopo due minuti considera la richiesta negata
  }
}

async function leggiTraccia(turno) {  // la traccia della domanda in corso, mentre il programma lavora
  const vista = document.getElementById("vista-traccia");
  try {
    const r = await fetch("/traccia");
    const dati = await r.json();
    if (dati.conferma) mostraConferma(dati.conferma); else if (confermaAperta) chiudiConferma();
    if (turno.risposta !== null) return;  // la risposta è già arrivata: vale quella
    const passi = dati.passi || [];
    if (JSON.stringify(passi) === JSON.stringify(turno.passi)) return;  // niente di nuovo: non si ridisegna
    const seguiva = inFondo(vista);
    turno.passi = passi;
    mostraTraccia();
    if (seguiva) vista.scrollTop = vista.scrollHeight;  // si resta in fondo solo se ci si era già
  } catch (errore) {
    // una lettura persa non è un problema: la prossima arriva fra poco, e la risposta finale le sostituisce
  }
}

async function invia(domanda) {
  const pulsante = document.querySelector("form button");
  pulsante.disabled = true;  // una domanda alla volta: la conversazione è una sola
  document.getElementById("benvenuto")?.remove();
  const tu = el("div", "msg tu"); tu.appendChild(el("span", "chi", "tu")); tu.appendChild(document.createTextNode(domanda));
  chat.appendChild(tu);
  const attesa = el("div", "msg ada"); attesa.appendChild(el("span", "chi", DATI.nome));
  attesa.appendChild(el("span", "pensa", "sta pensando…")); chat.appendChild(attesa);
  chat.scrollTop = chat.scrollHeight;
  const turno = {domanda, passi: [], risposta: null}, indice = stato.turni.length;
  stato.turni.push(turno);
  mostraTraccia();
  const lettura = setInterval(() => leggiTraccia(turno), OGNI_QUANTO);
  try {
    const r = await fetch("/domanda", {method: "POST", headers: {"Content-Type": "application/json"},
                                       body: JSON.stringify({domanda})});
    const dati = await r.json();
    clearInterval(lettura);
    chiudiConferma();  // la domanda è finita: nessuna conferma può essere ancora in attesa
    Object.assign(turno, {passi: dati.passi || [], risposta: dati.risposta || ""});
    rispostaInChat(attesa, turno, indice);
    numeri(turno.passi);
    mostraTraccia();
    mostraGrafico();
    mostraAzioni(dati.registro || []);
  } catch (errore) {
    clearInterval(lettura);
    turno.risposta = "";
    attesa.lastChild.textContent = "il programma non risponde: è ancora acceso nel terminale?";
    mostraTraccia();
  }
  pulsante.disabled = false;
  chat.scrollTop = chat.scrollHeight;
  const vista = document.getElementById("vista-traccia"); vista.scrollTop = vista.scrollHeight;
}

// --- avvio della pagina --------------------------------------------------------------------------

document.getElementById("nome").textContent = DATI.nome;
document.getElementById("modello-attivo").textContent = DATI.modello + (DATI.in_locale ? " · in locale" : " · online");
document.querySelectorAll(".schede button").forEach((b) => {
  b.prepend(icona(b.dataset.scheda));
  b.addEventListener("click", () => scheda(b.dataset.scheda));
});
document.querySelector("form button").append(icona("invia"));
document.getElementById("consenti").addEventListener("click", () => rispondiConferma("si"));
document.getElementById("sempre").addEventListener("click", () => rispondiConferma("sempre"));
document.getElementById("nega").addEventListener("click", () => rispondiConferma("no"));
document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && confermaAperta) rispondiConferma("no");  // Esc vale "nega"
});
document.getElementById("form").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const campoDomanda = document.getElementById("domanda"), domanda = campoDomanda.value.trim();
  if (!domanda || document.querySelector("form button").disabled) return;
  campoDomanda.value = "";
  invia(domanda);
});
numeri([]);
mostraTraccia();
mostraGrafico();
mostraAzioni([]);
