"""I dati inventati della classe 4B dell'Istituto Tecnico "Valle dei Bit".

I dati fissi (orario, verifiche, compiti) stanno qui. Quelli che cambiano (i voti e le
prenotazioni degli sportelli) si salvano in stato.json, accanto a questo file.
"""

import copy
import json
from pathlib import Path

STATO_FILE = Path(__file__).with_name("stato.json")  # lo stesso nome di cartella di questo file

CLASSE = "4B"

# Chi può usare il registro e con quale ruolo
UTENTI = {
    "luca": "studente",
    "giulia": "studente",
    "marco": "studente",
    "prof.rossi": "professore",
}

# Le sei ore di ogni giorno, nell'ordine
ORARIO = {
    "lunedì": ["italiano", "italiano", "matematica", "inglese", "informatica", "informatica"],
    "martedì": ["storia", "matematica", "matematica", "inglese", "sistemi", "educazione fisica"],
    "mercoledì": ["informatica", "informatica", "italiano", "storia", "matematica", "inglese"],
    "giovedì": ["matematica", "matematica", "sistemi", "sistemi", "italiano", "religione"],
    "venerdì": ["inglese", "storia", "informatica", "informatica", "italiano", "educazione fisica"],
}

# Le date sono nel formato AAAA-MM-GG, quello dello standard ISO 8601
VERIFICHE = [
    {"materia": "matematica", "data": "2026-12-03", "argomenti": "equazioni e disequazioni di secondo grado"},
    {"materia": "storia", "data": "2026-12-04", "argomenti": "la Rivoluzione francese, dal 1789 al Terrore"},
    {"materia": "inglese", "data": "2026-12-09", "argomenti": "present perfect e past simple"},
]

# I compiti da fare per ogni giorno
COMPITI = {
    "2026-12-01": [
        {"materia": "matematica", "testo": "esercizi 12-18 a pagina 210"},
        {"materia": "italiano", "testo": "leggere il capitolo 3 dei Promessi sposi"},
    ],
    "2026-12-02": [{"materia": "inglese", "testo": "workbook, pagina 45"}],
    "2026-12-03": [{"materia": "informatica", "testo": "finire l'esercizio sui cicli for"}],
}

# I dati che possono cambiare, come sono all'inizio
STATO_INIZIALE = {
    "voti": {
        "luca": [
            {"materia": "matematica", "voto": 6},
            {"materia": "storia", "voto": 7},
            {"materia": "inglese", "voto": 8},
            {"materia": "informatica", "voto": 9},
        ],
        "giulia": [
            {"materia": "matematica", "voto": 8},
            {"materia": "storia", "voto": 9},
            {"materia": "inglese", "voto": 7},
        ],
        "marco": [
            {"materia": "matematica", "voto": 5},
            {"materia": "storia", "voto": 6},
            {"materia": "informatica", "voto": 8},
        ],
    },
    # Gli sportelli di recupero: ore pomeridiane con un professore, con pochi posti da prenotare
    "sportelli": [
        {"materia": "matematica", "data": "2026-12-01", "ora": "14:30", "professore": "prof. Rossi",
         "aula": "aula 12", "posti": 2, "iscritti": ["giulia", "marco"]},
        {"materia": "matematica", "data": "2026-12-02", "ora": "15:00", "professore": "prof. Rossi",
         "aula": "aula 12", "posti": 4, "iscritti": ["marco"]},
        {"materia": "matematica", "data": "2026-12-04", "ora": "14:30", "professore": "prof. Rossi",
         "aula": "aula 12", "posti": 4, "iscritti": []},
        {"materia": "storia", "data": "2026-12-03", "ora": "14:30", "professore": "prof.ssa Verdi",
         "aula": "biblioteca", "posti": 5, "iscritti": ["giulia"]},
        {"materia": "inglese", "data": "2026-12-07", "ora": "14:30", "professore": "prof.ssa Bianchi",
         "aula": "laboratorio linguistico", "posti": 6, "iscritti": []},
    ],
}


def carica_stato() -> dict:
    """I dati che cambiano: quelli salvati in stato.json, oppure quelli iniziali."""
    stato = copy.deepcopy(STATO_INIZIALE)  # una copia, così i dati iniziali non vengono mai modificati
    if STATO_FILE.exists():  # le parti che mancano in un file salvato prima restano quelle iniziali
        stato.update(json.loads(STATO_FILE.read_text(encoding="utf-8")))
    return stato


def salva_stato(stato: dict) -> None:
    """Scrive i dati che cambiano in stato.json."""
    STATO_FILE.write_text(json.dumps(stato, indent=2, ensure_ascii=False), encoding="utf-8")


def azzera() -> None:
    """Cancella stato.json: dalla prossima lettura si riparte dai dati iniziali."""
    STATO_FILE.unlink(missing_ok=True)
