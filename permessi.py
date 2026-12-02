"""I permessi degli strumenti: quali si eseguono sempre, quali dopo una conferma, quali mai.

Le regole stanno in permessi.json, con le stesse tre parole dei code assistant veri
(Claude Code, per esempio, ha un settings.json fatto così):
  allow  lo strumento si esegue e basta
  ask    prima si chiede a chi usa l'assistente: "Consenti?"
  deny   non si esegue mai, qualunque cosa dica il modello
Se uno strumento è in più elenchi vince il più prudente (deny, poi ask). Se non è in
nessun elenco, si chiede: nel dubbio, decide una persona.

Il controllo lo fa il programma, prima di eseguire: il modello può chiedere quello che
vuole, ma non può saltare la regola.
"""

import json

import config

FILE = config.RADICE / "permessi.json"


def carica(percorso=FILE) -> dict:
    """Le regole: {"allow": [...], "ask": [...], "deny": [...]}. Senza file, nessuna regola: si chiede tutto."""
    if not percorso.exists():
        return {}
    return json.loads(percorso.read_text(encoding="utf-8")).get("permissions", {})


def regola(strumento: str, regole: dict) -> str:
    """"allow", "ask" o "deny" per questo strumento: vince il più prudente, e chi non è elencato chiede."""
    for decisione in ("deny", "ask", "allow"):
        if strumento in regole.get(decisione, []):
            return decisione
    return "ask"


def controlla(strumento: str, argomenti: dict, regole: dict | None = None, chiedi=None) -> str | None:
    """None se lo strumento si può eseguire; altrimenti il motivo, da rimandare al modello come risultato."""
    regole = carica() if regole is None else regole
    decisione = regola(strumento, regole)
    if decisione == "allow":
        return None
    if decisione == "deny":
        return f"Permesso negato: {strumento} è vietato in permessi.json"
    chiedi = chiedi or config.conferma  # "ask": decide chi usa l'assistente
    if chiedi(f"{strumento} {json.dumps(argomenti, ensure_ascii=False)}"):
        return None
    return f"Permesso negato: l'utente non ha consentito {strumento}"
