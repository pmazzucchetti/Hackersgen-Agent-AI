"""Il tracciamento del playground: registra cosa succede dietro le quinte.

Si attiva da solo con --web e non cambia il comportamento dei file delle lezioni. "Avvolge"
il client del modello e il collegamento al registro della scuola: ogni chiamata passa di
qui, diventa uno "span" (cosa, quando è iniziata, quanto è durata, com'è finita) e poi
prosegue normalmente.

Uno span entra nella traccia appena la chiamata parte, con stato "in_corso", e si completa
quando la chiamata finisce: così la pagina può mostrarlo mentre si aspetta la risposta.

È l'osservabilità in piccolo: nelle aziende si usano strumenti come Langfuse o
AgentCore Observability, ma l'idea è la stessa.
"""

import contextlib
import copy
import json
import math
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import openai

import config
from playground import tokenizzatore

AVVIO = []  # gli span prima della prima domanda (strumenti caricati, documenti indicizzati)
TURNO = []  # gli span della domanda in corso
REGISTRO = []  # l'audit: ogni strumento eseguito, in ogni domanda
_INDICE = []  # i pezzi di documento indicizzati all'avvio: coppie (testo, vettore)
_DA_CARICARE = object()
_TOKENIZZATORE = _DA_CARICARE  # letto da Ollama alla prima chiamata al modello; None se non disponibile

# Il server web risponde da più thread: mentre la lezione lavora, la pagina legge la traccia.
# Il lucchetto fa sì che la traccia non venga letta a metà di una modifica.
BLOCCO = threading.Lock()

_stato = {"domanda": None, "giro": 0, "t0": time.monotonic(), "chiamate": {}, "risultati_visti": set(),
          "id_mcp": 0, "logprobs": True, "classifica": None, "contatore": 0}

SPIEGA = {
    "modello": "Gli mandiamo TUTTA la conversazione (il modello non ricorda niente). Risponde con del "
               "testo, oppure chiede di usare uno strumento scrivendo un JSON con nome e argomenti.",
    "strumento": "Il modello ha chiesto, il nostro codice ha eseguito la funzione. Il risultato torna al "
                 "modello come un messaggio con ruolo \"tool\".",
    "mcp": "Il nostro programma chiede al registro, un server MCP, di eseguire lo strumento. "
           "Il risultato torna al modello come un messaggio con ruolo \"tool\".",
    "embedding": "Il testo diventa una lista di numeri: così si cercano i pezzi di documento più simili. "
                 "Il modello che risponde non vede mai questi numeri.",
}


def attiva(client):
    """Avvolge il client del modello e il registro, se presente. Restituisce il client."""
    client.chat.completions.create = _avvolgi_modello(client.chat.completions.create)
    client.embeddings.create = _avvolgi_embedding(client.embeddings.create)
    registro = sys.modules.get("registro")  # solo le lezioni che usano il registro della scuola
    if registro is not None and not getattr(registro.chiama, "_tracciata", False):
        registro.chiama = _avvolgi_mcp(registro.chiama)
        registro.strumenti = _avvolgi_elenco(registro.strumenti)
    return client


def nuovo_turno(domanda):
    """Apre la traccia di una nuova domanda.

    Le chiamate già viste restano in memoria: la conversazione rimanda al modello anche i
    risultati dei turni precedenti, e non devono comparire di nuovo.
    """
    with BLOCCO:
        TURNO.clear()
        _stato.update(domanda=domanda, giro=0, t0=time.monotonic(), classifica=None)


def istantanea():
    """Una copia degli span della domanda in corso, sicura da trasformare in JSON da un altro thread."""
    with BLOCCO:
        return copy.deepcopy(TURNO)


def utente_collegato():
    """Chi usa l'assistente: la variabile `utente` della lezione, se c'è, altrimenti config.UTENTE."""
    return getattr(sys.modules.get("__main__"), "utente", config.UTENTE)


def _ora_ms():
    """Millisecondi passati dall'inizio della domanda in corso."""
    return int((time.monotonic() - _stato["t0"]) * 1000)


def _span(tipo, nome, sotto, inizio, durata=None, errore=False, dettaglio=None, token=None, stato="fatto"):
    """Crea uno span e lo aggiunge alla traccia: all'avvio o alla domanda in corso."""
    _stato["contatore"] += 1
    span = {"tipo": tipo, "nome": nome, "sotto": sotto, "inizio": inizio, "durata": durata, "stato": stato,
            "ordine": _stato["contatore"], "durata_stimata": False, "errore": errore, "token": token, "spiega": SPIEGA[tipo],
            "dettaglio": dettaglio if dettaglio is not None else {}}
    with BLOCCO:
        (TURNO if _stato["domanda"] is not None else AVVIO).append(span)
    return span


def _aggiorna(span, **campi):
    """Cambia i campi di uno span già in traccia; `dettaglio` si unisce a quello che c'è."""
    with BLOCCO:
        span["dettaglio"].update(campi.pop("dettaglio", {}))
        span.update(campi)


@contextlib.contextmanager
def _in_corso(tipo, nome, sotto, dettaglio=None):
    """Mette uno span "in_corso" nella traccia per tutta la durata del blocco `with`.

    Alla fine scrive la durata e lo stato: "fatto", oppure "errore" se la chiamata è fallita
    (in quel caso l'eccezione prosegue, come senza tracciamento).
    """
    span = _span(tipo, nome, sotto, _ora_ms(), dettaglio=dettaglio, stato="in_corso")
    partenza = time.monotonic()
    try:
        yield span
    except BaseException:
        _aggiorna(span, durata=int((time.monotonic() - partenza) * 1000), stato="errore")
        raise
    _aggiorna(span, durata=int((time.monotonic() - partenza) * 1000), stato="fatto")


def _come_dict(messaggio):
    """Un messaggio come dizionario, sia che arrivi già così sia come oggetto della libreria openai."""
    return messaggio if isinstance(messaggio, dict) else messaggio.model_dump(exclude_none=True)


def _json_o_testo(testo):
    """Il testo convertito da JSON, se è JSON valido; altrimenti il testo così com'è."""
    try:
        return json.loads(testo)
    except (ValueError, TypeError):
        return testo


def _errore_di(risultato):
    """Il messaggio d'errore di un risultato del registro ({"errore": ...}), se c'è."""
    return risultato.get("errore") if isinstance(risultato, dict) else None


# --- il modello ------------------------------------------------------------------------

def _avvolgi_modello(crea):
    """Restituisce una versione di `chat.completions.create` che registra ogni chiamata."""

    def crea_tracciato(**richiesta):
        messaggi = [_come_dict(m) for m in richiesta.get("messages", [])]
        _risultati_nuovi(messaggi)
        _segna_pezzi_passati(messaggi)
        _stato["giro"] += 1
        offerti = [s["function"]["name"] for s in richiesta.get("tools") or []]
        testo = tokenizzatore.testo_chat(messaggi, offerti)  # None con gli strumenti
        divisore = _tokenizzatore() if testo else None
        pezzi_ingresso = divisore.pezzi(testo) if divisore else None
        opzioni = dict(richiesta)
        if not richiesta.get("tools") and _stato["logprobs"]:
            # Chiede anche le probabilità di ogni token scritto e delle 5 alternative più probabili
            opzioni.update(logprobs=True, top_logprobs=5)
        with _in_corso("modello", f"Modello · giro {_stato['giro']}", "…",
                       {"input": {"messages": messaggi, "tools": offerti}}) as span:
            try:
                risposta = crea(**opzioni)
            except (openai.BadRequestError, openai.UnprocessableEntityError):
                if "logprobs" not in opzioni:
                    raise
                # Forse il servizio non fornisce le probabilità: si ripete la chiamata senza. Se così
                # riesce, non si chiedono più; se fallisce di nuovo, l'errore era un altro e prosegue.
                del opzioni["logprobs"], opzioni["top_logprobs"]
                risposta = crea(**opzioni)
                _stato["logprobs"] = False
            _completa_modello(span, risposta, pezzi_ingresso)
        return risposta

    return crea_tracciato


def _tokenizzatore():
    """Il tokenizzatore del modello, letto una volta sola e solo da un Ollama sul proprio computer."""
    global _TOKENIZZATORE
    if _TOKENIZZATORE is _DA_CARICARE:
        indirizzo = urlparse(config.INDIRIZZO)
        locale = indirizzo.hostname in ("localhost", "127.0.0.1")
        base = f"{indirizzo.scheme}://{indirizzo.netloc}"  # l'indirizzo di Ollama senza "/v1"
        _TOKENIZZATORE = tokenizzatore.carica(base, config.MODELLO) if locale else None
    return _TOKENIZZATORE


def _completa_modello(span, risposta, pezzi_ingresso=None):
    """Scrive nello span cosa ha risposto il modello: testo oppure strumenti richiesti, e i token.

    I token in ingresso calcolati dal playground si tengono solo se sono tanti quanti ne ha contati
    il modello: se il conteggio non coincide, non si mostrano.
    """
    messaggio = risposta.choices[0].message
    uso = risposta.usage
    token = {"in": uso.prompt_tokens, "out": uso.completion_tokens} if uso else None
    if messaggio.tool_calls:
        sotto = "chiede: " + ", ".join(c.function.name for c in messaggio.tool_calls)
        for c in messaggio.tool_calls:  # si ricordano, per riconoscere i loro risultati al giro dopo
            _stato["chiamate"][c.id] = {"nome": c.function.name, "argomenti": c.function.arguments or "{}",
                                        "span": None, "fine": _ora_ms(), "ordine": span["ordine"]}
    else:
        sotto = "risponde: " + (messaggio.content or "").replace("\n", " ")[:90]
    verificati = pezzi_ingresso if pezzi_ingresso and token and len(pezzi_ingresso) == token["in"] else None
    _aggiorna(span, sotto=sotto, token=token,
              dettaglio={"output": _come_dict(messaggio), "probabilita": _probabilita(risposta),
                         "token_ingresso": verificati})


def _probabilita(risposta):
    """Le probabilità dei token della risposta, se il servizio le ha restituite, altrimenti None.

    L'API dà il logaritmo della probabilità (logprob): math.exp lo riporta a un numero fra 0 e 1.
    Dati incompleti o in un formato diverso non devono far fallire la chiamata: si rinuncia alle
    probabilità e basta.
    """
    logprobs = getattr(risposta.choices[0], "logprobs", None)
    pezzi = getattr(logprobs, "content", None) if logprobs else None
    if not pezzi:
        return None
    try:
        return [{"token": pezzo.token, "p": round(math.exp(pezzo.logprob), 3),
                 "alternative": [{"token": a.token, "p": round(math.exp(a.logprob), 3)}
                                 for a in pezzo.top_logprobs or []]}
                for pezzo in pezzi]
    except (TypeError, ValueError, AttributeError):
        return None


def _risultati_nuovi(messaggi):
    """I messaggi "tool" aggiunti dopo l'ultimo giro: i risultati degli strumenti eseguiti."""
    for m in messaggi:
        id_ = m.get("tool_call_id")
        if m.get("role") != "tool" or id_ in _stato["risultati_visti"]:
            continue
        _stato["risultati_visti"].add(id_)
        chiamata = _stato["chiamate"].get(id_, {"nome": "?", "argomenti": "{}", "span": None, "fine": _ora_ms(),
                                                "ordine": _stato["contatore"]})
        risultato = _json_o_testo(m.get("content", ""))
        if chiamata["span"] is None:  # eseguito dal codice della lezione, non dal registro
            _span_strumento(chiamata, risultato)
        _annota(chiamata["nome"], chiamata["argomenti"], risultato)


def _span_strumento(chiamata, risultato):
    """Lo span di una funzione eseguita dal codice della lezione.

    Il codice della lezione non è cronometrato: l'inizio è la fine della risposta del modello
    che l'ha chiesta, la fine è adesso (la chiamata successiva al modello). La durata è quindi
    una stima, e lo span si mette al suo posto in ordine di inizio.
    """
    adesso = _ora_ms()
    errore = _errore_di(risultato)
    dettaglio = {"argomenti": _json_o_testo(chiamata["argomenti"]), "risultato": risultato}
    if isinstance(errore, str) and errore.startswith("Permesso negato"):  # bloccato da permessi.py: mai eseguito
        dettaglio["negato"] = errore
    span = _span("strumento", chiamata["nome"], chiamata["argomenti"], chiamata["fine"],
                 durata=adesso - chiamata["fine"], errore=bool(errore), dettaglio=dettaglio)
    with BLOCCO:
        # Subito dopo la risposta del modello che l'ha chiesto, prima delle chiamate fatte al suo interno
        span.update(durata_stimata=True, ordine=chiamata["ordine"] + 0.5)
        TURNO.sort(key=lambda s: (s["inizio"], s["ordine"]))


def _annota(nome, argomenti, risultato):
    """Aggiunge una riga al registro delle azioni: chi, quando, quale strumento, con che esito."""
    errore = _errore_di(risultato)
    REGISTRO.append({"ora": datetime.now().strftime("%H:%M:%S"), "utente_collegato": utente_collegato(),
                     "domanda": _stato["domanda"], "strumento": nome, "argomenti": _json_o_testo(argomenti),
                     "esito": f"rifiutato: {errore}" if errore else "eseguito"})


# --- embedding e ricerca nei documenti ---------------------------------------------------

def _avvolgi_embedding(crea):
    """Restituisce una versione di `embeddings.create` che registra ogni chiamata.

    Con più testi insieme è l'indicizzazione dei documenti, e i vettori si tengono da parte;
    con un testo solo è una domanda, e si calcola quanto ogni pezzo indicizzato le somiglia.
    """

    def crea_tracciato(**richiesta):
        testi = richiesta.get("input", [])
        testi = [testi] if isinstance(testi, str) else list(testi)
        with _in_corso("embedding", f"Embedding di {len(testi)} testo/i", "…",
                       {"testi": [t[:120] for t in testi[:5]]}) as span:
            risposta = crea(**richiesta)
            vettori = [elemento.embedding for elemento in risposta.data]
            dettaglio = {"primi_numeri": vettori[0][:8] if vettori else []}
            if len(testi) > 1:
                _INDICE[:] = list(zip(testi, vettori))
            elif _INDICE and vettori:
                dettaglio["classifica"] = _classifica(vettori[0])
                _stato["classifica"] = dettaglio["classifica"]
            dimensioni = len(vettori[0]) if vettori else 0
            _aggiorna(span, sotto=f"{dimensioni} numeri per testo", dettaglio=dettaglio)
        return risposta

    return crea_tracciato


def _somiglianza(a, b):
    """Quanto si somigliano due vettori, con lo stesso calcolo di 05_rag.py: da 0 a 1."""
    prodotto = sum(x * y for x, y in zip(a, b))
    norme = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return prodotto / norme if norme else 0.0


def _classifica(vettore_domanda):
    """Tutti i pezzi indicizzati, dal più simile alla domanda al meno simile."""
    righe = [{"titolo": testo.split("\n")[0].removeprefix("## ").strip(), "testo": testo,
              "somiglianza": round(_somiglianza(vettore_domanda, vettore), 3), "passato": False}
             for testo, vettore in _INDICE]
    return sorted(righe, key=lambda riga: riga["somiglianza"], reverse=True)


def _segna_pezzi_passati(messaggi):
    """Segna i pezzi della classifica il cui testo arriva al modello in questa richiesta.

    Si guardano solo i messaggi dopo l'ultima risposta del modello: quelli prima sono la storia
    della chat, e contengono i pezzi delle domande precedenti.
    """
    if not _stato["classifica"]:
        return
    ultima = max((i for i, m in enumerate(messaggi) if m.get("role") == "assistant"), default=-1)
    testi = []
    for m in messaggi[ultima + 1:]:
        contenuto = _json_o_testo(m.get("content") or "")  # un risultato in JSON va decodificato: "\n" torna a capo
        testi += [str(x) for x in contenuto] if isinstance(contenuto, list) else [str(contenuto)]
    tutto = "\n".join(testi)
    with BLOCCO:
        for riga in _stato["classifica"]:
            riga["passato"] = riga["testo"] in tutto
    _stato["classifica"] = None


# --- il registro della scuola (MCP) -------------------------------------------------------

def _avvio_server():
    """Come parte il server del registro, se c'è un token: lo script e il token, accorciato.

    Con il login il token non viaggia nella richiesta JSON-RPC: sta nell'ambiente del processo
    del server (registro.accedi). Nella traccia si vede solo l'inizio: anche questo è un log,
    e un token intero in un log è un token rubato.
    """
    server = getattr(sys.modules.get("registro"), "SERVER", None)
    token = (getattr(server, "env", None) or {}).get("REGISTRO_TOKEN")
    if not token:
        return {}
    script = Path(server.args[0])
    return {"avvio": {"server": f"{script.parent.name}/{script.name}",
                      "REGISTRO_TOKEN": f"{token[:6]}… ({len(token)} caratteri)"}}


def _avvolgi_mcp(chiama):
    """Restituisce una versione di `registro.chiama` che registra la richiesta JSON-RPC e la risposta."""

    def chiama_tracciata(nome, argomenti):
        _stato["id_mcp"] += 1
        # La richiesta come viaggia nel protocollo MCP: un messaggio JSON-RPC con metodo e parametri
        richiesta = {"jsonrpc": "2.0", "id": _stato["id_mcp"], "method": "tools/call",
                     "params": {"name": nome, "arguments": argomenti}}
        with _in_corso("mcp", f"tools/call · {nome}", json.dumps(argomenti, ensure_ascii=False),
                       {**_avvio_server(), "richiesta": richiesta}) as span:
            risultato = chiama(nome, argomenti)
            risposta = _json_o_testo(risultato)
            _aggiorna(span, errore=bool(_errore_di(risposta)), dettaglio={"risposta": risposta})
        _collega_alla_chiamata(nome, span)
        return risultato

    chiama_tracciata._tracciata = True  # segno per non avvolgere due volte la stessa funzione
    return chiama_tracciata


def _collega_alla_chiamata(nome, span):
    """Lega lo span MCP alla tool call del modello, così il risultato non compare due volte."""
    for chiamata in _stato["chiamate"].values():
        if chiamata["nome"] == nome and chiamata["span"] is None:
            chiamata["span"] = span
            return


def _avvolgi_elenco(strumenti):
    """Restituisce una versione di `registro.strumenti` che registra la richiesta tools/list."""

    def strumenti_tracciati():
        with _in_corso("mcp", "tools/list", "…",
                       {**_avvio_server(), "richiesta": {"jsonrpc": "2.0", "id": 0, "method": "tools/list"}}) as span:
            elenco = strumenti()
            nomi = ", ".join(s["function"]["name"] for s in elenco)
            _aggiorna(span, sotto=f"{len(elenco)} strumenti: {nomi}", dettaglio={"strumenti": elenco})
        return elenco

    return strumenti_tracciati
