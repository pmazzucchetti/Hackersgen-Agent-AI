"""Approfondimento: la memoria lunga.

La memoria della chat (lezione 3) è la lista dei messaggi: chiudi il programma e sparisce.
Qui Ada ha anche una memoria lunga, in due pezzi che conoscete già:
  1. uno strumento, ricorda, con cui il modello salva i fatti importanti in memoria.json
  2. a ogni domanda si cercano i ricordi più simili, come nel RAG della lezione 3,
     e si passano al modello insieme alla domanda
Chiudete, rilanciate: si ricorda ancora.

Lancia: uv run extra/memoria_lunga.py   (con --web si apre nel browser)
Prova:  "sono allergico alle noci", poi esci e rilancia: "cosa mi porto da mangiare in gita?"
Per ricominciare da zero: cancellate memoria.json
"""

import json
import math

import config

config.controlla_modello()
config.controlla_modello(config.MODELLO_EMBEDDING)
llm = config.client()
FILE_MEMORIA = config.RADICE / "memoria.json"  # resta sul disco tra un lancio e l'altro
MAX_PASSI = 4


def somiglianza(a, b):
    """Quanto si somigliano due vettori: 1 = parlano della stessa cosa, 0 = niente in comune."""
    prodotto = sum(x * y for x, y in zip(a, b))
    return prodotto / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def carica_ricordi():
    """Tutti i ricordi salvati: una lista di {"fatto": testo, "vettore": numeri}."""
    if not FILE_MEMORIA.exists():
        return []
    return json.loads(FILE_MEMORIA.read_text(encoding="utf-8"))


def ricorda(fatto):
    """Lo strumento: salva un fatto con il suo vettore, così poi si può ritrovare per somiglianza."""
    vettore = llm.embeddings.create(model=config.MODELLO_EMBEDDING, input=[fatto]).data[0].embedding
    ricordi = carica_ricordi() + [{"fatto": fatto, "vettore": vettore}]
    FILE_MEMORIA.write_text(json.dumps(ricordi, ensure_ascii=False), encoding="utf-8")
    return json.dumps({"ricordato": fatto}, ensure_ascii=False)


def ricordi_simili(domanda, quanti):
    """I `quanti` fatti più simili alla domanda, dal più vicino: è il RAG, sulla memoria."""
    ricordi = carica_ricordi()
    if not ricordi:
        return []
    v_domanda = llm.embeddings.create(model=config.MODELLO_EMBEDDING, input=[domanda]).data[0].embedding
    classifica = sorted(ricordi, key=lambda r: somiglianza(v_domanda, r["vettore"]), reverse=True)
    return [r["fatto"] for r in classifica[:quanti]]


RICORDA = {"type": "function", "function": {
    "name": "ricorda",
    "description": "Salva nella memoria lunga un fatto importante sull'utente (gusti, bisogni, abitudini, "
                   "scadenze personali), per ricordarlo anche nelle prossime conversazioni",
    "parameters": {"type": "object", "required": ["fatto"], "properties": {
        "fatto": {"type": "string", "description": "il fatto in una frase, in terza persona"}}}}}

messaggi = [{"role": "system", "content": f"""Sei {config.NOME_ASSISTENTE}, l'assistente della 4B.
Rispondi in breve, dando del tu. Stai parlando con {config.UTENTE}. {config.CALENDARIO}
Quando ti dice qualcosa di importante su di sé, salvalo con lo strumento ricorda, senza chiedere.
Con la domanda ti passo anche i ricordi della memoria lunga: usali solo se servono."""}]


def rispondi(domanda):
    """Cerca i ricordi più vicini, li passa con la domanda, poi il ciclo dell'agent della lezione 4."""
    trovati = ricordi_simili(domanda, 3)
    print("  [ricordi trovati: " + (" | ".join(trovati) or "nessuno") + "]")
    elenco = "\n".join(f"- {fatto}" for fatto in trovati) or "(nessuno)"
    messaggi.append({"role": "user", "content": f"Ricordi:\n{elenco}\n\nDomanda: {domanda}"})
    for giro in range(MAX_PASSI):
        messaggio = llm.chat.completions.create(model=config.MODELLO, messages=messaggi, tools=[RICORDA]).choices[0].message
        messaggi.append(messaggio)
        if not messaggio.tool_calls:
            return messaggio.content
        for chiamata in messaggio.tool_calls:
            fatto = json.loads(chiamata.function.arguments or "{}").get("fatto", "")
            print(f"  [ricorda: {fatto}]")
            messaggi.append({"role": "tool", "tool_call_id": chiamata.id, "content": ricorda(fatto)})
    return "Mi fermo qui: troppi passi."


config.chat(rispondi, nome=config.NOME_ASSISTENTE)
