# Lezione 3 — Il nostro assistente *sa*

Ogni azienda oggi vuole il suo assistente AI. Costruiamo il nostro, per la classe 4B: un
passo alla volta, partendo ogni volta da un problema che vediamo sullo schermo.

Le slide della lezione: [slide/lezione3.pdf](../slide/lezione3.pdf).

Ogni file è una **chat**: lo lanci dalla cartella del progetto, fai le tue domande e
scrivi `esci` (o premi Ctrl+C) per finire.

```bash
uv run lezione3/01_prima_chiamata.py
```

Il trucco per seguire la lezione: **la domanda che un passo sbaglia, il passo dopo la
risolve.** Provate le stesse domande in due file vicini.

| File | Cosa chiedere | Cosa osservare |
|---|---|---|
| `01_prima_chiamata.py` | "cos'è la RAM?", "mi chiamo Luca", poi "qual è il mio nome?" | Risponde bene, ma non ricorda: ogni domanda è una chiamata a sé. Guarda i token in ingresso e in uscita |
| `02_chat.py` | "mi chiamo Luca", "qual è il mio nome?"; poi, in una chat nuova, "chi sei?" | Ora ricorda: i token in ingresso crescono, quelli in uscita no. Ma dice di essere Qwen |
| `03_chi_sei.py` | "chi sei?", "quando ho la verifica di storia?" | Ha un nome e uno scopo, ma la data della verifica se la inventa |
| `04_contesto.py` | "quando ho la verifica di storia?", "che ore sono?", "fino a che ora posso entrare in ritardo?" | Sa chi sei, dove sei e che giorno è; sul regolamento non sa rispondere. E se gli chiedi di prenotarti lo sportello di recupero? |
| `05_rag.py` | "fino a che ora posso entrare in ritardo?", "posso usare il telefono in classe?", "quando c'è il torneo di calcetto?" | Cerca nel regolamento e nella bacheca e risponde con le regole vere |

## Com'è fatta la repo

Il primo file usa solo la libreria `openai`: tutto quello che serve sta lì dentro. Dal secondo
in poi la parte ripetitiva è raccolta in pochi file comuni, così ogni lezione contiene solo
il codice del concetto nuovo.

| Dove | Cosa contiene |
|---|---|
| `config.py` | Dove sta il modello (indirizzo, chiave, nome), il nome dell'assistente, chi lo sta usando, la data e l'ora della scuola simulata, e `chat()`, il ciclo che legge le domande e stampa le risposte |
| `scuola/` | La scuola simulata: i dati della 4B, il regolamento, la bacheca e il server MCP del registro |
| `registro.py` | Il collegamento al server MCP della scuola (lezione 4) |
| `playground/` | La chat nel browser con il dietro le quinte: si apre aggiungendo `--web` al comando |

```bash
uv run lezione3/02_chat.py --web
```

Il playground mostra, per ogni domanda, cosa riceve il modello (tutti i messaggi, con i loro
ruoli), quanti token entrano ed escono, con quali probabilità il modello ha scelto ogni pezzo
di risposta e, quando si cercano i documenti, quanto ogni paragrafo è simile alla domanda.

## Provate a cambiare

- In `config.py`, `NOME_ASSISTENTE`: battezzate il vostro assistente.
- In `03_chi_sei.py`, il `SYSTEM_PROMPT`: fatelo rispondere come un pirata, o solo in inglese.
- In `04_contesto.py`, togliete la riga "non inventare" e chiedete una verifica che non c'è.
- In `05_rag.py`, guardate quali pezzi trova per domande diverse: "posso uscire prima per una visita medica?",
  "chi ha caricato gli appunti di storia?".

## Se qualcosa non va

- **"Ollama non risponde"**: apri l'app Ollama e riprova.
- **Risposte diverse dalle nostre**: è normale, il modello non risponde mai due volte uguale.
- **Molto lento**: con 8 GB di RAM ogni risposta può richiedere 10-20 secondi.
- **I file vanno lanciati dalla cartella del progetto** (`Hackersgen-Agent-AI`), non da `lezione3`.
