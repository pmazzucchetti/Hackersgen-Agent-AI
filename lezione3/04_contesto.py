"""Lezione 3, passo 4: il contesto.

Il modello sa tante cose del mondo, ma niente di chi gli sta scrivendo: non conosce le
verifiche della 4B e non sa nemmeno che giorno è oggi. Le app di chat risolvono così:
insieme alla domanda passano al modello quello che sanno di te in quel momento (chi sei,
dove ti trovi, data e ora) e i dati che servono. Qui il system prompt ha due parti:
chi è l'assistente, e il contesto che l'app aggiunge.

Lancia: uv run lezione3/04_contesto.py   (con --web si apre nel browser)
Prova:  "quando ho la verifica di storia?", "che ore sono?",
        "fino a che ora posso entrare in ritardo?",
        "prenotami lo sportello di matematica di mercoledì"
"""

from datetime import date

import config
from scuola import dati

config.controlla_modello()
llm = config.client()

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]

# Parte 1: chi è l'assistente, come al passo 3
CHI_SEI = f"""Sei {config.NOME_ASSISTENTE}, l'assistente AI degli studenti dell'Istituto Tecnico "Valle dei Bit".
Aiuti con orario, verifiche, compiti e regole della scuola.
Rispondi in italiano, in modo breve e amichevole, dando del tu."""


def contesto_app():
    """Parte 2: il contesto che l'app aggiunge da sola, senza che l'utente lo scriva."""
    # Una riga per verifica, con il giorno della settimana già scritto: un modello piccolo
    # sbaglia facilmente a ricavarlo da solo dalla data
    verifiche = ""
    for v in dati.VERIFICHE:
        giorno = GIORNI[date.fromisoformat(v["data"]).weekday()]  # weekday(): 0 = lunedì, 6 = domenica
        verifiche += f"- {v['materia']}: {giorno} {v['data']}, argomenti: {v['argomenti']}\n"
    return f"""## Contesto dell'app (aggiunto automaticamente)
Utente: {config.UTENTE}, classe {config.CLASSE_UTENTE}
Posizione approssimativa: {config.CITTA}
Oggi: {config.DATA_DI_OGGI}, ore {config.ORA_DI_OGGI}
{config.CALENDARIO}
Prossime verifiche della classe:
{verifiche}Usa solo queste informazioni sulla scuola. Se una cosa non c'è, dillo: non inventare."""


SYSTEM_PROMPT = CHI_SEI + "\n\n" + contesto_app()

messaggi = [{"role": "system", "content": SYSTEM_PROMPT}]  # il system prompt è sempre il primo messaggio


def rispondi(domanda):
    """Aggiunge la domanda alla conversazione e la manda al modello, system prompt compreso."""
    messaggi.append({"role": "user", "content": domanda})
    risposta = llm.chat.completions.create(model=config.MODELLO, messages=messaggi)
    testo = risposta.choices[0].message.content
    messaggi.append({"role": "assistant", "content": testo})
    return testo


config.chat(rispondi, nome=config.NOME_ASSISTENTE)
