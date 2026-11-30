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
├── scuola/         il sistema simulato della scuola (server MCP e documenti)
├── lezione3/       la prima lezione di laboratorio
├── lezione4/       in arrivo dopo la lezione 3
├── playground/     la chat nel browser, con il dietro le quinte (--web)
└── tests/          i test del codice
```

Ogni lezione ha la sua cartella con il punto di partenza: se ne hai persa una, riparti da
lì. Le cartelle arrivano man mano che si fanno le lezioni.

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
