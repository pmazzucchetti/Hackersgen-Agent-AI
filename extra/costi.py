"""Approfondimento: i costi. Un modello piccolo per le domande facili, e una cache.

Con un modello online ogni token si paga; con Ollama si paga in tempo. Due idee per spendere meno:
  1. il routing: le domande facili vanno a un modello più piccolo, che costa meno
  2. la cache: una risposta già data si riusa, senza chiamare nessun modello
Lo script fa le stesse domande due volte, prima tutte al modello grande e senza cache, poi con
routing e cache, e confronta i token e i secondi.

Lancia: uv run extra/costi.py   (serve anche il modello piccolo: ollama pull qwen3:1.7b)
"""

import math
import os
import string
import time

import config
from scuola import dati

MODELLO_PICCOLO = os.getenv("MODELLO_PICCOLO", "qwen3:1.7b")
CACHE_PER_UTENTE = True  # provate False: a chi arrivano i voti di Luca?

config.controlla_modello()
config.controlla_modello(MODELLO_PICCOLO)
config.controlla_modello(config.MODELLO_EMBEDDING)
llm = config.client()

# Le domande della prova: chi la fa, e cosa chiede. Alcune tornano, scritte un po' diverse.
DOMANDE = [
    ("luca", "Chi sei?"),
    ("luca", "Quando ho la verifica di matematica?"),
    ("luca", "Come mi organizzo per studiare per le verifiche di questa settimana?"),
    ("luca", "Che voti ho?"),
    ("marco", "Che voti ho?"),
    ("luca", "quando ho la verifica di matematica"),
    ("marco", "Chi sei?"),
    ("luca", "chi sei"),
]


def somiglianza(a, b):
    """Quanto si somigliano due vettori: 1 = parlano della stessa cosa, 0 = niente in comune."""
    prodotto = sum(x * y for x, y in zip(a, b))
    return prodotto / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def vettore(testo):
    """L'embedding di un testo, come nel RAG della lezione 3."""
    return llm.embeddings.create(model=config.MODELLO_EMBEDDING, input=[testo]).data[0].embedding


# --- Il routing: a quale modello va una domanda ---
# Domande di esempio per ogni modello. Una domanda nuova va al modello dell'esempio più simile.
ESEMPI = {
    MODELLO_PICCOLO: [vettore(d) for d in ["Chi sei?", "Ciao!", "Quando ho la verifica di storia?",
                                           "Che voto ho in inglese?", "Che compiti ho per domani?"]],
    config.MODELLO: [vettore(d) for d in ["Spiegami le disequazioni di secondo grado",
                                          "Come mi preparo per l'interrogazione?",
                                          "Scrivimi un riassunto della Rivoluzione francese",
                                          "Aiutami a organizzare lo studio della settimana"]],
}


def instrada(domanda):
    """Il modello a cui mandare la domanda: quello dell'esempio più simile."""
    v = vettore(domanda)
    return max(ESEMPI, key=lambda modello: max(somiglianza(v, esempio) for esempio in ESEMPI[modello]))


# --- La cache: le risposte già date ---

def normalizza(domanda):
    """La domanda senza maiuscole, punteggiatura e spazi in più: "Chi sei?" e "chi sei" sono la stessa."""
    senza_punti = domanda.lower().translate(str.maketrans("", "", string.punctuation))
    return " ".join(senza_punti.split())


def chiave(utente, domanda):
    """Sotto quale nome si salva una risposta nella cache."""
    if CACHE_PER_UTENTE:
        return (utente, normalizza(domanda))  # ognuno ha le sue risposte
    return normalizza(domanda)  # una cache sola per tutti


def system_prompt(utente):
    """Il system prompt per chi fa la domanda, con i suoi voti: la risposta dipende da chi chiede."""
    voti = dati.carica_stato()["voti"].get(utente, [])
    return f"""Sei {config.NOME_ASSISTENTE}, l'assistente AI della classe 4B dell'Istituto Tecnico "Valle dei Bit".
Rispondi in italiano, in breve, dando del tu. Stai parlando con {utente}. {config.CALENDARIO}
Prossime verifiche: {dati.VERIFICHE}
I voti di {utente}: {voti}"""


def chiedi(modello, utente, domanda):
    """Una chiamata al modello: la risposta e i token spesi, in ingresso più in uscita."""
    # qwen3:1.7b ragiona prima di rispondere: utile per i problemi, solo token in più per le domande facili
    opzioni = {"reasoning_effort": "none"} if modello == MODELLO_PICCOLO else {}
    messaggi = [{"role": "system", "content": system_prompt(utente)}, {"role": "user", "content": domanda}]
    risposta = llm.chat.completions.create(model=modello, messages=messaggi, **opzioni)
    return risposta.choices[0].message.content, risposta.usage.prompt_tokens + risposta.usage.completion_tokens


def rispondi(utente, domanda, cache, routing=True):
    """La risposta, da dove arriva (la cache o un modello) e quanti token è costata."""
    if cache is not None and chiave(utente, domanda) in cache:
        return cache[chiave(utente, domanda)], "cache", 0
    modello = instrada(domanda) if routing else config.MODELLO
    testo, token = chiedi(modello, utente, domanda)
    if cache is not None:
        cache[chiave(utente, domanda)] = testo
    return testo, modello, token


def prova(titolo, routing, cache):
    """Fa tutte le DOMANDE e stampa da dove arriva ogni risposta; restituisce i token per modello e i secondi."""
    print(f"\n{titolo}")
    token_per_modello, inizio = {}, time.monotonic()
    for utente, domanda in DOMANDE:
        partenza = time.monotonic()
        testo, dove, token = rispondi(utente, domanda, cache, routing)
        token_per_modello[dove] = token_per_modello.get(dove, 0) + token
        anteprima = testo.replace("\n", " ")[:50]
        print(f"  {utente:6} {domanda[:38]:38} {dove:18} {token:5} token {time.monotonic() - partenza:5.1f} s  → {anteprima}")
    secondi = time.monotonic() - inizio
    print(f"  Totale: {secondi:.1f} secondi, token per modello: {token_per_modello}")
    return token_per_modello, secondi


prima, secondi_prima = prova("Tutto al modello grande, senza cache:", routing=False, cache=None)
dopo, secondi_dopo = prova("Con routing e cache:", routing=True, cache={})
print(f"\nAl modello grande: {prima.get(config.MODELLO, 0)} token prima, {dopo.get(config.MODELLO, 0)} dopo.")
print(f"Al modello piccolo: {dopo.get(MODELLO_PICCOLO, 0)} token, che costano meno: è più piccolo e più veloce.")
print(f"Tempo: {secondi_prima:.1f} secondi prima, {secondi_dopo:.1f} dopo.")
