"""Approfondimento: i dati personali. Email e telefoni si tolgono prima che il testo arrivi al modello.

Quello che mandate a un modello online esce dal vostro computer: può finire nei log del
servizio, o servire ad addestrare il modello. Un'email o un numero di telefono, nella maggior
parte delle domande, al modello non serve. Qui il programma li sostituisce con [email] e
[telefono] prima di mandare il testo, e il modello capisce lo stesso.

Lancia: uv run extra/dati_personali.py
"""

import re

import config

config.controlla_modello()
llm = config.client()

# Le due regole, scritte come espressioni regolari: lo schema del testo da cercare
EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"  # qualcosa, una chiocciola, un dominio con almeno un punto
TELEFONO = r"(?<!\d)(?:\+39[ .-]?)?(?:3\d{2}|0\d{1,3})[ .-]?\d{3,4}[ .-]?\d{3,4}(?!\d)"  # cellulare (3..) o fisso (0..)

# Messaggi come quelli che arrivano a un assistente della scuola
MESSAGGI = [
    "Buongiorno, sono la mamma di Luca. Domani non viene a scuola perché ha la febbre. "
    "Per qualunque cosa scrivete a anna.bianchi@gmail.com o chiamate il 347 123 4567.",
    "Avviso: il torneo di calcetto è spostato a venerdì. Iscrizioni dal prof. Verdi, 02 1234 5678.",
    "Ciao Ada, mi scrivi una mail per il prof di storia? La mia è marco_2008@outlook.it, "
    "il mio numero +39 333-9876543. Gli chiedo di spostare l'interrogazione.",
    "Se serve, mi trovate a giulia punto neri chiocciola gmail punto com.",
]


def nascondi(testo):
    """Il testo con email e numeri di telefono al posto di [email] e [telefono]."""
    testo = re.sub(EMAIL, "[email]", testo)
    return re.sub(TELEFONO, "[telefono]", testo)


for messaggio in MESSAGGI:
    pulito = nascondi(messaggio)
    risposta = llm.chat.completions.create(model=config.MODELLO, messages=[
        {"role": "system", "content": "Riassumi il messaggio in una riga, in italiano."},
        {"role": "user", "content": pulito},  # al modello arriva solo il testo pulito
    ]).choices[0].message.content
    print(f"\nPrima:   {messaggio}")
    print(f"Pulito:  {pulito}")
    print(f"Riassunto del modello: {risposta.strip()}")
