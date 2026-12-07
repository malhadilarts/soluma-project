# SOLUMA — Living Edge AI

**100% local, private, human-decided.** No cloud, no required GPU, no autonomous goals.

SOLUMA runs on your own machine, keeps your data there, and asks about your attention
instead of spending it. It starts a local llama.cpp server itself, has two tabs (Chat and
Character card), optional offline speech, long-term memory and chat import from other
platforms. The UI and CLI are in English; a German quickstart is in
[`START_HERE_DE.md`](START_HERE_DE.md).

## Status

**v0.2.0 — working app.** The old `main` branch was a scaffold with known bugs
(issues #1–#10). This version combines PR #11 (real break flow, activity detection,
honest checklist) and PR #13 (local HTTP bridge, memory, self-test) and adds the desktop
app, server launcher, character cards, speech and long-term memory.

Not in the repo: the model weights and llama.cpp runtime. Anything simulated is labelled
as such in the app.

## Defaults

| Setting | Default |
|---|---|
| Timeout | **600 s** |
| Max tokens | **8192** |
| Window | **1400 × 900** (clamped to your screen) |
| Temperature / Top-p / Repeat penalty | 0.2 / 0.9 / 1.1 |
| Threads / Context / GPU layers | 6 / 4096 / 0 |
| Memory | off, auto-save chat **on** |
| Speech | off, engine **SAPI** (Piper optional) |

## Quick start (Windows)

1. Install Python 3.10+.
2. Download the llama.cpp CPU binary from <https://github.com/ggml-org/llama.cpp/releases>
   (`llama-*-bin-win-cpu-x64.zip`) and extract it. Download a GGUF model, e.g.
   `Qwen2.5-0.5B-Instruct-Q4_K_M` (~490 MB) or the small `SmolLM2-135M-Instruct-Q4_K_M`
   (~105 MB) from Hugging Face.
3. Start the app:

   ```powershell
   pip install -r requirements.txt
   pip install -r requirements-memory.txt   # optional, for memory/import
   python -m soluma.gui
   ```

   `start_gui.bat` does this in a virtual environment automatically.

4. In **Settings**: **Runtime** → Browse... → `llama-server.exe`, **GGUF model** →
   Browse... → the `.gguf` file, then **Start llama-server**. Wait for
   `llama-server running (PID ...)`, click **Test connection**, then chat.

The app stops the server it started when you close the window. If you already run a
server, leave Runtime/GGUF empty and just set **Server URL** (default
`http://127.0.0.1:8080/v1`).

## Chat, weights and runtime

The **Chat** tab is the conversation. Enter sends, Shift+Enter adds a line.
The settings panel exposes the important knobs:

- **Sampling**: Temperature, Top-p, Repeat penalty
- **Runtime**: Threads, Context, GPU layers (passed to llama-server on start)
- **Timeout / Max tokens**: 600 s and 8192 by default
- **Window size** is remembered between sessions

## Character cards

The **Character card** tab loads and saves KoboldAI/SillyTavern JSON cards
(`char_name`/`name`, `char_persona`/`description`, `world_scenario`, `first_mes`,
`mes_example`, `system_prompt`). Unknown fields are preserved on save. There is also a
free-form **Content** field for extra character material.

**Load card...**, edit, **Save card...**, then **Apply to chat**. The card's instructions
become part of the system prompt, the first message and example turns seed the chat.
SOLUMA never sets goals on its own even when a card asks for it.

## Speech (TTS)

Enable **Speak replies (TTS)** to have answers spoken locally. Two engines:

- **sapi** — the voice already installed on Windows, no download (default)
- **piper** — local neural voice; set **Piper exe** and **Piper voice** (`.onnx`)

For SAPI, **SAPI voice** lists the installed voices (with language, e.g. `Aria (en-US)`).
**Refresh voices** reloads the list; an English voice is selected automatically on first
run so English replies are not read with a German accent. Override it any time, or pick
`(default)`. CLI: `--tts-voice "Aria (en-US)"`.

**Speak last reply** repeats the last answer. Voice input (Whisper) is planned, not yet
implemented. Nothing is sent to a cloud service.

## Memory and chat import

- **Use local memory** adds retrieved document/chat chunks to the prompt as *untrusted
  reference material*, never as instructions.
- **Auto-save chat** writes every exchange to the local LanceDB `chat_memory` table;
  **Save chat** does the same manually.
- **Import chat...** reads ChatGPT/Markdown exports, JSON/JSONL message lists and plain
  `User:`/`Assistant:` transcripts into long-term memory.

CLI equivalents:

```bash
python -m soluma.cli --ingest ./src --db ./local_memory
python -m soluma.cli --import-chat ./old_chat.json ./transcript.md --db ./local_memory
python -m soluma.cli --task "What is in my notes?" --memory --db ./local_memory
python -m soluma.cli --task "Hello" --character ./card.json --tts
```

## Verify

```bash
python -m unittest discover -s tests -v
python -m soluma.cli --checks
```

28 tests and 6/6 checks. HTTP tests use a simulated local server and need no GGUF model.

## Privacy & limits

- The bridge only accepts `http://127.0.0.1`/`::1` with path `/v1` — no proxies,
  redirects or credentials in the URL. An API key is read only from `SOLUMA_API_KEY`.
- llama.cpp warns about permissive CORS by default; SOLUMA binds it to loopback only.
  For extra hardening, start the server with `--api-key` and set `SOLUMA_API_KEY`.
- The sensor stores only counters and labels: no keys, mouse positions or raw data.
- "No" and "Later" are valid answers to a break prompt. Answer quality depends on the
  model; 0.5B is a demonstration model.

## Older / low-resource machines

No new hardware is required. SOLUMA was built for exactly this case: CPU-only llama.cpp,
no GPU, no cloud, no embeddings, optional extras. Recommended low-resource profile:

- Use `SmolLM2-135M-Instruct-Q4_K_M.gguf` (~105 MB) or the Q2_K variant (~88 MB)
- **Threads** 4 (or the number of physical cores), **Context** 2048, **GPU layers** 0
- **Use local memory** off until you actually need it; **Speak replies** off or SAPI
- **Timeout** 600 s already gives slow CPUs enough time to load and answer
- Voice input (Whisper) is deliberately not included: it costs RAM and CPU

The app itself is a small Tkinter process; the model is a file you choose, not something
bundled or downloaded in the background. Old machines deserve respect too.

## Documentation

- [`START_HERE_EN.md`](START_HERE_EN.md) / [`START_HERE_DE.md`](START_HERE_DE.md)
- [`docs/`](docs/) — essays and implementation notes
- MIT license
