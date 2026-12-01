"""Lezione 4, passo 1: dal dire al fare (tool calling).

A "prenotami lo sportello di matematica" un modello che sa solo scrivere testo può
soltanto rispondere: che non può farlo, oppure "fatto!" senza aver fatto niente.
Il tool calling: al modello si descrive una funzione. Il modello non la esegue: scrive un
JSON con il nome e gli argomenti. È il programma a eseguirla e a rimandargli il risultato.

Lancia: uv run lezione4/01_prenota.py
Prova:  "prenotami lo sportello di matematica di mercoledì", poi lo stesso per martedì,
        poi "ho la verifica di matematica: prenotami uno sportello prima della verifica"
"""

import json

import config
from scuola import dati

config.controlla_modello()
llm = config.client()


def prenota_sportello(materia, data):
    """Prenota un posto per l'utente collegato, se lo sportello esiste, non è pieno e non è già prenotato."""
    stato = dati.carica_stato()
    for sportello in stato["sportelli"]:
        if sportello["materia"] == materia.lower() and sportello["data"] == data:
            if config.UTENTE in sportello["iscritti"]:
                return {"errore": "Sei già prenotato"}
            if len(sportello["iscritti"]) >= sportello["posti"]:
                return {"errore": "Lo sportello è pieno"}
            sportello["iscritti"].append(config.UTENTE)
            dati.salva_stato(stato)  # la prenotazione resta anche dopo la chiusura del programma
            return {"fatto": True, "ora": sportello["ora"], "aula": sportello["aula"]}
    return {"errore": f"Nessuno sportello di {materia} il {data}"}


# La descrizione della funzione, nel formato che il modello capisce (JSON Schema)
STRUMENTO = {"type": "function", "function": {
    "name": "prenota_sportello",
    "description": "Prenota un posto allo sportello di recupero (ripasso pomeridiano con un professore)",
    "parameters": {"type": "object", "required": ["materia", "data"], "properties": {
        "materia": {"type": "string"},
        "data": {"type": "string", "description": "AAAA-MM-GG"},
    }},
}}

messaggi = [{"role": "system", "content": f"Sei {config.NOME_ASSISTENTE}, l'assistente della 4B. {config.CALENDARIO}"}]


def rispondi(domanda):
    """Una domanda: il modello risponde, oppure chiede lo strumento; in quel caso lo si esegue e si richiama il modello."""
    messaggi.append({"role": "user", "content": domanda})
    # Insieme ai messaggi si passa l'elenco degli strumenti che il modello può chiedere
    messaggio = llm.chat.completions.create(model=config.MODELLO, messages=messaggi, tools=[STRUMENTO]).choices[0].message
    messaggi.append(messaggio)  # anche la richiesta dello strumento entra nella conversazione
    if not messaggio.tool_calls:  # nessuno strumento richiesto: la risposta è testo
        return messaggio.content

    for chiamata in messaggio.tool_calls:
        argomenti = json.loads(chiamata.function.arguments)  # gli argomenti arrivano come testo JSON
        print(f"  [il modello chiede: {chiamata.function.name} {argomenti}]")
        risultato = prenota_sportello(argomenti["materia"], argomenti["data"])  # siamo NOI a eseguirla
        print(f"  [risultato: {risultato}]")
        # Il risultato torna al modello come messaggio con ruolo "tool", legato alla richiesta dal suo id
        messaggi.append({"role": "tool", "tool_call_id": chiamata.id, "content": json.dumps(risultato)})

    # Seconda chiamata: il modello legge il risultato e scrive la risposta
    messaggio = llm.chat.completions.create(model=config.MODELLO, messages=messaggi).choices[0].message
    messaggi.append(messaggio)
    return messaggio.content


config.chat(rispondi, nome=config.NOME_ASSISTENTE)
