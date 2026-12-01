"""Lezione 4, passo 7: il vostro assistente.

Tutto insieme: la chat che ricorda, il system prompt con nome e calendario, il loop
dell'agent, gli strumenti del registro via MCP con il login, il registro delle azioni, e la
ricerca nei documenti della scuola della lezione 3, che qui diventa uno strumento
in più: è l'agent a decidere quando cercare. Non è più un chatbot: è un agent.

Lancia: uv run lezione4/07_assistente.py   (all'inizio ti chiede utente e password)
"""

import getpass
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import config
import registro
from scuola import accesso

config.controlla_modello()
config.controlla_modello(config.MODELLO_EMBEDDING)
llm = config.client()
MAX_PASSI = 6  # il numero massimo di chiamate al modello per una domanda

# --- La ricerca nei documenti (lezione 3, passo 5), trasformata in uno strumento ---
pezzi = []  # i paragrafi dei documenti: ognuno inizia con "## "
for nome_file in ["regolamento.md", "bacheca.md"]:
    for paragrafo in Path(config.RADICE, "scuola", nome_file).read_text(encoding="utf-8").split("\n## ")[1:]:
        pezzi.append("## " + paragrafo)
# Un vettore per ogni paragrafo, calcolati una volta sola all'avvio
vettori = [e.embedding for e in llm.embeddings.create(model=config.MODELLO_EMBEDDING, input=pezzi).data]


def somiglianza(a, b):
    """Quanto si somigliano due vettori: 1 = parlano della stessa cosa, 0 = niente in comune."""
    prodotto = sum(x * y for x, y in zip(a, b))
    return prodotto / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def cerca_documenti(domanda):
    """I due paragrafi più simili alla domanda, come testo JSON: è il risultato dello strumento."""
    v_domanda = llm.embeddings.create(model=config.MODELLO_EMBEDDING, input=[domanda]).data[0].embedding
    classifica = []
    for pezzo, vettore in zip(pezzi, vettori):
        classifica.append((somiglianza(v_domanda, vettore), pezzo))
    classifica.sort(reverse=True)
    return json.dumps([classifica[0][1], classifica[1][1]], ensure_ascii=False)


CERCA = {"type": "function", "function": {
    "name": "cerca_documenti",
    "description": "Cerca nel regolamento della scuola e negli avvisi della bacheca della classe. Usalo per ogni domanda su regole, divieti, eventi e avvisi",
    "parameters": {"type": "object", "required": ["domanda"], "properties": {"domanda": {"type": "string"}}}}}

# --- Il login (passo 5), e il registro delle azioni ---
utente = input("Utente (luca, giulia, marco, prof.rossi): ").strip().lower()
token = accesso.login(utente, getpass.getpass("Password: "))
if token is None:
    print("Utente o password sbagliati.")
    sys.exit(1)
registro.accedi(token)
STRUMENTI = registro.strumenti() + [CERCA]  # gli strumenti del registro con il login, più quello eseguito qui


def annota(strumento, argomenti, risultato):
    """Aggiunge una riga a registro.log: un oggetto JSON per riga (il formato JSON Lines)."""
    riga = {"ora": datetime.now().isoformat(timespec="seconds"), "utente": utente,
            "strumento": strumento, "argomenti": argomenti, "risultato": json.loads(risultato)}
    with open(config.RADICE / "registro.log", "a", encoding="utf-8") as log:
        log.write(json.dumps(riga, ensure_ascii=False) + "\n")


# --- L'agent ---
SYSTEM_PROMPT = f"""Sei {config.NOME_ASSISTENTE}, l'assistente AI degli studenti della classe 4B
dell'Istituto Tecnico "Valle dei Bit". Rispondi in italiano, in breve, dando del tu. {config.CALENDARIO}
Stai parlando con {utente}.
Per ogni domanda su regole, divieti, eventi o avvisi chiama SUBITO cerca_documenti, senza chiedere il permesso.
Per fare un'azione usa SEMPRE lo strumento: non dire mai di aver fatto qualcosa che non hai fatto."""

messaggi = [{"role": "system", "content": SYSTEM_PROMPT}]


def rispondi(domanda):
    """Il ciclo dell'agent: chiama il modello, esegue gli strumenti che chiede, ricomincia."""
    messaggi.append({"role": "user", "content": domanda})
    for giro in range(MAX_PASSI):
        messaggio = llm.chat.completions.create(model=config.MODELLO, messages=messaggi, tools=STRUMENTI).choices[0].message
        messaggi.append(messaggio)
        if not messaggio.tool_calls:
            return messaggio.content
        for chiamata in messaggio.tool_calls:
            argomenti = json.loads(chiamata.function.arguments or "{}")
            print(f"  [{chiamata.function.name} {argomenti}]")
            if chiamata.function.name == "cerca_documenti":  # questo strumento lo esegue il programma
                risultato = cerca_documenti(argomenti.get("domanda", domanda))
            else:  # tutti gli altri, il registro via MCP
                risultato = registro.chiama(chiamata.function.name, argomenti)
            annota(chiamata.function.name, argomenti, risultato)
            messaggi.append({"role": "tool", "tool_call_id": chiamata.id, "content": risultato})
    return "Mi fermo qui: troppi passi."


config.chat(rispondi, nome=config.NOME_ASSISTENTE)
