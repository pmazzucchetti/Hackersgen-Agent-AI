# HackersGen Live 2026 — AI Agent

Il codice dei laboratori della live HackersGen sugli **AI Agent**: lezioni 3 e 4,
*Costruisco e miglioro*.

## Il progetto: un assistente scolastico

Ogni azienda oggi vuole il suo assistente AI. Costruiamo il nostro, da zero, in Python:
**Ada**, l'assistente degli studenti della classe 4B. Un passo alla volta impara a:

- presentarsi e rispondere come vogliamo noi;
- sapere quando sono le verifiche e cosa dice il regolamento della scuola;
- fare cose: prenotare lo sportello di recupero, leggere i voti, e (solo per i professori) cambiarli.

La scuola, l'Istituto Tecnico "Valle dei Bit", non esiste: è un **registro elettronico
simulato** (in `scuola/`) che l'agent usa attraverso **MCP**, lo standard con cui gli agent
si collegano a strumenti e servizi esterni.

Il modello di AI gira **sul tuo computer**, con Ollama: niente account, niente costi,
nessun dato che esce dal tuo PC.

In diretta usiamo lo **stesso modello** che hai tu, `qwen3:4b-instruct`: quello che vedi in
live succede anche sul tuo PC. Cambiano solo i tempi, che dipendono dalla memoria del computer.
È un modello piccolo, e a volte sbaglia: guardarlo sbagliare fa parte delle lezioni.

> Vuoi provare un modello online? In `config.py` cambia l'indirizzo, la chiave e il nome del
> modello: il resto del codice resta uguale. Fa eccezione il primo esercizio della lezione 3,
> che ha questi valori scritti al suo interno.

## Prima della live

Segui **[SETUP.md](SETUP.md)** e lancia la verifica: deve essere tutta verde.

## Com'è fatta la repository

```
Hackersgen-Agent-AI/
├── SETUP.md        la guida per preparare l'ambiente
├── verifica.py     controlla che sia tutto pronto
├── config.py       le impostazioni: modello, nome dell'assistente, chi sei
├── registro.py     il collegamento al registro della scuola
├── permessi.json   quali strumenti si eseguono, quali chiedono il permesso, quali mai
├── permessi.py     il controllo dei permessi, prima di ogni strumento
├── scuola/         il sistema simulato della scuola (server MCP e documenti)
├── lezione3/       la prima lezione di laboratorio
├── lezione4/       la seconda lezione di laboratorio
├── extra/          approfondimenti per chi è curioso
├── playground/     la chat nel browser, con il dietro le quinte (--web)
├── slide/          le slide delle lezioni, in PDF
└── tests/          i test del codice
```

Ogni lezione ha la sua cartella con il punto di partenza: se ne hai persa una, riparti da
lì. Le cartelle arrivano man mano che si fanno le lezioni, e le slide dopo ogni lezione.

## Il playground: guardare dietro le quinte

Ogni esercizio, dal secondo della lezione 3 in poi, si può aprire nel browser aggiungendo
`--web` al comando:

```bash
uv run lezione3/02_chat.py --web
```

A sinistra la chat, a destra cosa succede davvero: i messaggi che arrivano al modello, i
token in ingresso e in uscita, con quali probabilità il modello ha scelto ogni pezzo di
risposta, e quali paragrafi dei documenti ha trovato la ricerca. Il playground gira solo sul
tuo computer.

## Aggiornare il codice

Prima di ogni lezione, dalla cartella del progetto:

```bash
git pull
uv sync
```

`uv sync` serve ogni volta: installa le librerie e i moduli nuovi arrivati con il codice.

## Problemi comuni durante le lezioni

| Problema | Soluzione |
|---|---|
| Manca la cartella della lezione (per esempio `lezione3`) | Il codice arriva il giorno della lezione: dalla cartella del progetto lancia `git pull` e poi `uv sync`. Non creare la cartella a mano e non scaricare lo zip: al prossimo `git pull` avresti dei conflitti |
| `No module named 'openai'` (o un'altra libreria) | Lancia i file con `uv run`, non con `python`: `uv run lezione3/01_prima_chiamata.py`. Se non basta, `uv sync`. Non serve `pip install`: installerebbe la libreria fuori dal progetto |
| VS Code sottolinea `from openai import OpenAI`: "Impossibile risolvere l'importazione" | È l'editor che non usa l'ambiente del progetto: con `uv run` il programma funziona lo stesso. Per togliere l'avviso: `Ctrl+Shift+P` (`Cmd+Shift+P` su Mac) → **Python: Select Interpreter** → quello nella cartella `.venv` |
| Non trova un file o una cartella (`No such file or directory`) | Lancia i comandi dalla cartella del progetto, `Hackersgen-Agent-AI`, non da dentro `lezione3`. In VS Code apri la cartella del progetto con **File → Apri cartella**: il terminale integrato parte già da lì |
| `git pull` si ferma perché hai modificato dei file (`Your local changes would be overwritten`) | Metti da parte le tue modifiche con `git stash`, poi `git pull` e `uv sync`. Per riprenderle: `git stash pop` |

Per i problemi di installazione (Ollama, uv, Windows) guarda [SETUP.md](SETUP.md#problemi-frequenti).

## Come usare l'AI per farti aiutare

Usare un assistente AI (ChatGPT, Gemini, Claude...) per capire un errore o un concetto è
una buona idea. Due regole:

- **Dagli il contesto:** sistema operativo, comando, errore completo.
- **Capisci prima di copiare:** l'AI sbaglia, e lo vedremo proprio in queste lezioni.

## Vuoi contribuire?

La repository è aperta. Se trovi un errore, hai un'idea per un esercizio o vuoi
migliorare la guida: fai un fork, lavora sulla tua copia e apri una pull request. Per
segnalare un problema o fare una domanda va benissimo anche una issue.

Il codice è rilasciato con licenza [MIT](LICENSE): puoi riusarlo come vuoi, anche nei
tuoi progetti.
