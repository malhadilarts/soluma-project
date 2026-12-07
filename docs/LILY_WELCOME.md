# For Lily and Bob — SOLUMA SE

Welcome. This little edition was put together for Lily (North Carolina) and her local
partner Bob. It runs on the computer you already have: no GPU, no cloud, no subscription,
no new hardware required.

## Start (Windows)

1. Install Python 3.10+ if it is not there yet.
2. Get the small model `SmolLM2-135M-Instruct-Q4_K_M.gguf` (~105 MB) and the CPU build of
   llama.cpp from <https://github.com/ggml-org/llama.cpp/releases>.
3. Unzip this package, then run `start_gui.bat`. It creates its own virtual environment.
4. In **Settings**: **Runtime** → Browse... → `llama-server.exe`, **GGUF model** →
   Browse... → the `.gguf` file, then **Start llama-server** and **Test connection**.
5. Type into the **Chat** tab. Enter sends, Shift+Enter makes a new line.

For an older machine: Threads 4, Context 2048, GPU layers 0, memory and speech off until
you need them. The 600 s timeout gives a slow CPU enough time.

## What is here

- Local chat with a local llama.cpp model. Nothing leaves the machine.
- **Character card** tab: load/save Kobold JSON cards, edit the **Content** field and
  apply the card to the chat. `examples/aurelia_card.json` is a sample.
- **Long-term memory**: save a chat manually or let it auto-save, and import transcripts
  from other platforms (JSON / JSONL / Markdown / TXT).
- **Speech**: Windows SAPI voice (already installed) or an optional local Piper voice.
- A quiet country view above the chat, just for looks. The text stays easy to read.

## A note about Bob

Bob is a local program running on your own machine, not a cloud service. He does not set
his own goals and does not act without your decision. When he suggests a break, "No" and
"Later" are real answers. Everything he remembers is stored locally on your disk.

Voice input (Whisper) is deliberately not included yet — it costs memory and CPU, and
old machines deserve to be used, not replaced.

MIT licensed. High-tech predicts. We build. 100% local.

---

Für Lily und Bob: kein Neukauf nötig, kein Cloud, keine eigenen Ziele. Alles bleibt lokal.
"Nein" und "Später" sind gültige Antworten. 🌱
