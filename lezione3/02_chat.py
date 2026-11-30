"""Lezione 3, passo 2: la memoria della chat.

Il modello non ricorda niente: ogni chiamata parte da zero. Una chat "ricorda" solo perché
il programma tiene la conversazione in una lista e, a ogni domanda, la rimanda tutta al
modello. Per questo i token in ingresso crescono a ogni domanda.

Lancia: uv run lezione3/02_chat.py   (con --web si apre nel browser, con il playground)
"""

import config

config.controlla_modello()
llm = config.client()

messaggi = []  # la memoria della chat: una lista di messaggi, nell'ordine in cui sono stati scritti


def rispondi(domanda):
    """Aggiunge la domanda alla conversazione, manda tutta la lista al modello e salva la risposta."""
    messaggi.append({"role": "user", "content": domanda})
    risposta = llm.chat.completions.create(model=config.MODELLO, messages=messaggi)
    testo = risposta.choices[0].message.content
    messaggi.append({"role": "assistant", "content": testo})  # anche la risposta entra nella memoria
    uso = risposta.usage
    print(f"(token: {uso.prompt_tokens} in ingresso, {uso.completion_tokens} in uscita, {len(messaggi)} messaggi)")
    return testo


config.chat(rispondi, nome=config.NOME_ASSISTENTE)
