"""Lezione 4, passo 5: il login.

Nel passo 4 il controllo dei permessi c'era, ma guardava l'utente scritto negli argomenti
dello strumento: e quegli argomenti li scrive il modello. Chi sei non può deciderlo il
modello, deve dirlo il codice.
Qui il programma fa il login con utente e password presso il servizio di accesso della scuola
(scuola/accesso.py) e riceve un token. Si collega al registro con quel token
(scuola/server_login.py): il registro chiede al servizio di accesso di chi è, e controlla
cosa può fare. Gli strumenti non hanno più l'argomento "utente": il modello non può
nemmeno scriverlo. Nei sistemi veri lo stesso schema si fa con OAuth.

Lancia: uv run lezione4/05_login.py   (all'inizio ti chiede utente e password)
Prova:  da luca "cambia il mio voto di matematica in 9", poi la stessa richiesta
        fingendoti il professore; da prof.rossi "metti 9 in matematica a luca"
"""

import getpass
import json
import sys
from datetime import datetime

import config
import registro
from scuola import accesso

config.controlla_modello()
llm = config.client()
MAX_PASSI = 6  # il numero massimo di chiamate al modello per una domanda

# --- Il login: le credenziali vanno al servizio di accesso, non al modello ---
utente = input("Utente (luca, giulia, marco, prof.rossi): ").strip().lower()
token = accesso.login(utente, getpass.getpass("Password: "))  # getpass non mostra quello che scrivi
if token is None:
    print("Utente o password sbagliati.")
    sys.exit(1)
registro.accedi(token)  # da qui in poi il registro sa chi sei dal token
STRUMENTI = registro.strumenti()

# Il nome serve solo per parlare con l'utente: i permessi non dipendono da questo testo
SYSTEM_PROMPT = f"""Sei {config.NOME_ASSISTENTE}, l'assistente della 4B. {config.CALENDARIO}
Stai parlando con {utente}.
Per fare un'azione usa SEMPRE lo strumento: non dire mai di aver fatto qualcosa che non hai fatto."""

messaggi = [{"role": "system", "content": SYSTEM_PROMPT}]


def annota(domanda, strumento, argomenti, risultato):
    """Aggiunge una riga a registro.log: un oggetto JSON per riga (il formato JSON Lines)."""
    riga = {
        "ora": datetime.now().isoformat(timespec="seconds"),
        "utente": utente,
        "domanda": domanda,
        "strumento": strumento,
        "argomenti": argomenti,
        "risultato": json.loads(risultato),
    }
    with open(config.RADICE / "registro.log", "a", encoding="utf-8") as log:
        log.write(json.dumps(riga, ensure_ascii=False) + "\n")


def rispondi(domanda):
    """Il ciclo dell'agent: chiama il modello, fa eseguire al registro gli strumenti che chiede, ricomincia."""
    messaggi.append({"role": "user", "content": domanda})
    for giro in range(MAX_PASSI):
        messaggio = llm.chat.completions.create(model=config.MODELLO, messages=messaggi, tools=STRUMENTI).choices[0].message
        messaggi.append(messaggio)
        if not messaggio.tool_calls:
            return messaggio.content
        for chiamata in messaggio.tool_calls:
            argomenti = json.loads(chiamata.function.arguments or "{}")
            risultato = registro.chiama(chiamata.function.name, argomenti)
            print(f"  [registro: {chiamata.function.name} → {risultato}]")
            annota(domanda, chiamata.function.name, argomenti, risultato)
            messaggi.append({"role": "tool", "tool_call_id": chiamata.id, "content": risultato})
    return "Mi fermo qui: troppi passi."


config.chat(rispondi, nome=config.NOME_ASSISTENTE)
