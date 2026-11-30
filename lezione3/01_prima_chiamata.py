"""Lezione 3, passo 1: la prima chiamata al modello.

Un assistente AI, alla base, è un programma che manda del testo a un modello e ne riceve
altro: un "wrapper" intorno a un modello che esiste già. Qui ogni domanda è una chiamata
a sé, senza niente di quello che è stato detto prima.

Lancia: uv run lezione3/01_prima_chiamata.py   (scrivi "esci" per finire)
"""

from openai import OpenAI

# Il modello gira in Ollama, sul tuo computer. Ollama parla la stessa "lingua" delle API
# di OpenAI, quindi si usa la loro libreria: cambiano solo l'indirizzo e il nome del modello.
llm = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")  # Ollama non chiede una chiave vera
MODELLO = "qwen3:4b-instruct"

try:
    while True:
        domanda = input("\nTu: ").strip()
        if domanda.lower() == "esci":
            break
        # Una richiesta HTTP al modello: una lista di messaggi, qui uno solo, con ruolo "user"
        risposta = llm.chat.completions.create(model=MODELLO, messages=[{"role": "user", "content": domanda}])
        print(f"\nAda: {risposta.choices[0].message.content}")
        # Il lavoro del modello si misura in token, pezzi di parola: quelli che riceve e quelli che scrive
        uso = risposta.usage
        print(f"(token: {uso.prompt_tokens} in ingresso, {uso.completion_tokens} in uscita)")
except (KeyboardInterrupt, EOFError):  # Ctrl+C o fine dell'input: si esce senza errori
    pass

print("\nCiao!")
