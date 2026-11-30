"""Il tokenizzatore: come il testo diventa token prima di arrivare al modello.

Un modello non legge lettere né parole: legge token, pezzi di testo presi da un vocabolario
fisso (per qwen3 sono 151.936). Il tokenizzatore fa parte del pacchetto del modello e lavora
prima del modello: Ollama lo usa per trasformare in token tutto quello che gli mandiamo.

Ollama non offre un comando per farselo restituire, ma fornisce le regole del tokenizzatore
(l'endpoint /api/show): qui le stesse regole vengono applicate in Python. Il risultato si
confronta sempre con il conteggio di Ollama, e il playground lo mostra solo se coincide.

Il metodo è il BPE a livello di byte (byte-level Byte Pair Encoding), lo stesso di GPT-2:
1. il testo si divide in "parole" con un'espressione regolare (lettere, numeri, spazi, simboli);
2. ogni parola diventa una sequenza di byte, ognuno scritto come un carattere;
3. si uniscono a coppie i pezzi vicini, seguendo l'elenco delle unioni ("merges") in ordine di
   priorità, finché nessuna coppia si può più unire.
"""

import codecs
import json
import re
import urllib.request

# I segnaposto che separano i messaggi: per il modello ognuno è un token solo
SEGNAPOSTO = re.compile(r"(<\|im_start\|>|<\|im_end\|>|<\|endoftext\|>)")

# Come si divide il testo in "parole" prima delle unioni (tokenizzatore "qwen2"). L'originale usa
# le classi Unicode \p{L} (lettere) e \p{N} (numeri): qui sono scritte con le classi di Python,
# [^\W\d_] per le lettere e \d per i numeri.
PAROLE = re.compile(
    r"(?i:'s|'t|'re|'ve|'m|'ll|'d)"  # le forme contratte dell'inglese
    r"|[^\r\n\w]?[^\W\d_]+"          # lettere, con al più un simbolo o uno spazio davanti
    r"|\d"                           # un numero è sempre una cifra alla volta
    r"| ?[^\s\w]+[\r\n]*"            # punteggiatura e simboli
    r"|\s*[\r\n]+"                   # gli a capo
    r"|\s+(?!\S)|\s+"                # gli spazi
)


def _byte_in_caratteri() -> dict[int, str]:
    """La mappa di GPT-2 da byte (0-255) a carattere stampabile: lo spazio diventa "Ġ", l'a capo "Ċ"."""
    visibili = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    caratteri = visibili[:]
    altri = 0
    for byte in range(256):
        if byte not in visibili:  # i byte non stampabili prendono i caratteri dopo il 255
            visibili.append(byte)
            caratteri.append(256 + altri)
            altri += 1
    return dict(zip(visibili, map(chr, caratteri)))


BYTE_IN_CARATTERE = _byte_in_caratteri()
CARATTERE_IN_BYTE = {carattere: byte for byte, carattere in BYTE_IN_CARATTERE.items()}


class Tokenizzatore:
    """Divide un testo in token, con l'elenco delle unioni del modello."""

    def __init__(self, unioni: list[str]):
        # La posizione nell'elenco è la priorità: l'unione più in alto si applica per prima
        self.priorita = {tuple(unione.split(" ")): i for i, unione in enumerate(unioni)}

    def pezzi(self, testo: str) -> list[str]:
        """I token del testo, ognuno riportato in testo leggibile.

        Un carattere fatto di più byte (una lettera accentata, un'emoji) può finire diviso fra due
        token: il decodificatore incrementale tiene da parte i byte incompleti, quindi il primo
        token risulta vuoto e il carattere intero compare nel token che lo completa.
        """
        decodifica = codecs.getincrementaldecoder("utf-8")(errors="replace")
        risultato = []
        for parte in SEGNAPOSTO.split(testo):
            if not parte:
                continue
            if SEGNAPOSTO.fullmatch(parte):
                risultato.append(parte)
                continue
            for parola in PAROLE.findall(parte):
                caratteri = "".join(BYTE_IN_CARATTERE[b] for b in parola.encode("utf-8"))
                risultato += [decodifica.decode(bytes(CARATTERE_IN_BYTE[c] for c in pezzo))
                              for pezzo in self._unisci(caratteri)]
        return risultato

    def _unisci(self, parola: str) -> list[str]:
        """Le unioni BPE: finché c'è una coppia vicina nell'elenco, si unisce quella con priorità più alta."""
        pezzi = list(parola)
        while len(pezzi) > 1:
            coppie = [(self.priorita.get((a, b)), i) for i, (a, b) in enumerate(zip(pezzi, pezzi[1:]))]
            coppie = [(p, i) for p, i in coppie if p is not None]
            if not coppie:
                break
            _, i = min(coppie)
            pezzi[i:i + 2] = [pezzi[i] + pezzi[i + 1]]
        return pezzi


def testo_chat(messaggi: list[dict], strumenti=None) -> str | None:
    """La conversazione come la riceve il modello: un testo unico, con i segnaposto fra i messaggi.

    È il formato ChatML usato da qwen3. Con gli strumenti il testo ha un'altra forma (le loro
    descrizioni entrano nel messaggio di sistema): in quel caso si restituisce None.
    """
    if strumenti:
        return None
    testo = ""
    for m in messaggi:
        if m.get("role") not in ("system", "user", "assistant") or not isinstance(m.get("content"), str):
            return None
        testo += f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n"
    return testo + "<|im_start|>assistant\n"  # da qui in poi scrive il modello


def carica(indirizzo_ollama: str, modello: str) -> Tokenizzatore | None:
    """Il tokenizzatore del modello, letto da Ollama. None se non è un tokenizzatore di questo tipo
    o se Ollama non risponde: in quel caso il playground non mostra i token in ingresso."""
    richiesta = urllib.request.Request(
        indirizzo_ollama.rstrip("/") + "/api/show", data=json.dumps({"model": modello, "verbose": True}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(richiesta, timeout=10) as risposta:
            informazioni = json.load(risposta).get("model_info", {})
    except (OSError, ValueError):
        return None
    if informazioni.get("tokenizer.ggml.model") != "gpt2" or informazioni.get("tokenizer.ggml.pre") != "qwen2":
        return None
    return Tokenizzatore(informazioni.get("tokenizer.ggml.merges") or [])
