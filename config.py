"""Impostazioni comuni a tutti i file delle lezioni.

Per usare un modello online invece di quello sul tuo computer basta cambiare INDIRIZZO,
CHIAVE e MODELLO qui sotto (o le variabili d'ambiente con lo stesso nome). Vale per tutte
le lezioni tranne lezione3/01_prima_chiamata.py, che scrive questi valori al suo interno.
"""

import os
import sys
from pathlib import Path

from openai import APIConnectionError, OpenAI

# La cartella della repo: i file della scuola e registro.log si trovano a partire da qui,
# qualunque sia la cartella da cui si lancia una lezione
RADICE = Path(__file__).resolve().parent

# Dove sta il modello: Ollama sul tuo computer, oppure un servizio online
INDIRIZZO = os.getenv("INDIRIZZO", "http://localhost:11434/v1")
CHIAVE = os.getenv("CHIAVE", "ollama")
MODELLO = os.getenv("MODELLO", "qwen3:4b-instruct")
MODELLO_EMBEDDING = os.getenv("MODELLO_EMBEDDING", "qwen3-embedding:0.6b")

# Il nostro assistente: dagli il nome che vuoi
NOME_ASSISTENTE = "Ada"

# Chi sta usando l'assistente (un "login" finto): "luca", "giulia", "marco" o "prof.rossi"
UTENTE = "luca"

CLASSE_UTENTE = "4B"  # la classe di chi usa l'assistente

# Dove si trova chi usa l'assistente: una posizione approssimativa, come quella che un'app
# ricava dal telefono (inventata, come tutta la scuola)
CITTA = "Lecco"

# Oggi, per la scuola simulata: data e ora fisse, così le prove danno sempre lo stesso risultato
DATA_DI_OGGI = "2026-11-30"
ORA_DI_OGGI = "16:20"
CALENDARIO = (
    "Oggi è lunedì 2026-11-30. Questa settimana: martedì 2026-12-01, mercoledì 2026-12-02, "
    "giovedì 2026-12-03, venerdì 2026-12-04. Le date si scrivono nel formato AAAA-MM-GG."
)


def client() -> OpenAI:
    """Il client della libreria openai, puntato su INDIRIZZO: lo usano tutte le lezioni."""
    llm = OpenAI(base_url=INDIRIZZO, api_key=CHIAVE)
    if "--web" in sys.argv:  # con --web ogni chiamata viene registrata per il playground (vedi playground/traccia.py)
        from playground import traccia

        return traccia.attiva(llm)
    return llm


def controlla_modello(modello: str = MODELLO) -> None:
    """Esce con un messaggio chiaro se il modello non è raggiungibile."""
    try:
        disponibili = [m.id for m in client().models.list()]  # l'endpoint /v1/models elenca i modelli disponibili
    except APIConnectionError:
        print(f"Ollama (o il servizio in {INDIRIZZO}) non risponde: è acceso?")
        sys.exit(1)
    if modello not in disponibili and f"{modello}:latest" not in disponibili:
        print(f"Il modello {modello} non c'è. Con Ollama: ollama pull {modello}")
        sys.exit(1)


def conferma(azione: str) -> str:
    """Chiede a chi usa l'assistente se consentire un'azione: "si", "sempre" o "no".

    Nel terminale si scrive s, sempre o n; con --web compare un pop-up. Nel dubbio la risposta
    è no: invio a vuoto, una risposta strana, nessuno alla tastiera.
    """
    if "--web" in sys.argv:
        from playground import interfaccia

        return interfaccia.chiedi_conferma(azione)
    try:
        risposta = input(f"\n  {NOME_ASSISTENTE} vuole eseguire: {azione}\n"
                         "  Consenti? [s = sì, sempre = sì e non chiedere più, N = no] ").strip().lower()
    except EOFError:
        return "no"
    if risposta == "sempre":
        return "sempre"
    return "si" if risposta in ("s", "si", "sì") else "no"


def chat(rispondi, nome: str = "Assistente") -> None:
    """Il ciclo di una chat nel terminale: legge le domande, stampa le risposte, si ferma con "esci".

    `rispondi` è la funzione che ogni lezione scrive: riceve la domanda e restituisce la risposta.
    Con --web nel comando la chat si apre nel browser (vedi playground/interfaccia.py).
    """
    if "--web" in sys.argv:
        from playground import interfaccia

        interfaccia.avvia(rispondi, nome)
        return
    print("Scrivi la tua domanda (\"esci\" per finire).")
    try:
        while True:
            try:
                domanda = input("\nTu: ").strip()
            except EOFError:
                break
            if domanda.lower() == "esci":
                break
            if domanda:
                print(f"\n{nome}: {rispondi(domanda)}")
    except KeyboardInterrupt:  # Ctrl+C in qualunque momento chiude la chat senza errori
        pass
    print("\nCiao!")
