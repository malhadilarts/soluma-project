# Hi Lily and Bob — what changed since the original repo

This is SOLUMA SE (v0.2.0), a Special Edition for Lily and Bob. Here is plain-language
summary of what we changed compared with the repository on GitHub.

## What the repo actually was

The `main` branch was a **scaffold, not a working app**:

- `main.py` only searched an empty LanceDB folder and printed a stub line; no model ran.
- `main_with_pause.py` printed a break question but never read the answer.
- `sensor_daemon.py` counted time forever, never reset, and imported `pynput` without using it.
- `human_taste_benchmark.py` grepped its own source code and reported "4/4 = 100%"
  self-determination — it measured nothing.
- The quickstart described commands that did not exist, `src/`, `lance_db/` and `gallery/`
  were empty, and the poster was a 1-byte placeholder.
- There were 10 open issues describing exactly these problems and 3 unmerged pull requests.

## What we built from it

We took the useful parts of **PR #11** (real break flow, activity detection, honest checks)
and **PR #13** (local HTTP inference bridge, memory, self-test) and made one working app:

1. **Real local inference.** A loopback-only bridge to llama.cpp (`/v1/chat/completions`).
   No cloud, no proxy, no redirects, no silent stub fallback. If no server is running, it
   says so clearly.
2. **Server launcher in the app.** Choose `llama-server.exe` and a GGUF model, press
   **Start llama-server**, wait for `Loading local model...`, then chat. Stopping the app
   stops the server it started.
3. **Breaks the human decides.** After ~50 minutes a gentle question, after ~60 a firmer
   one — with **Yes / No / Decide later** as real answers. `pynput` gives real activity
   detection (counters only, no keys or positions); without it, a timer runs and is
   labelled as a simulation.
4. **Honest Human Taste Check.** Six checks that call real functions and can fail —
   Goal Refusal, Pause Asked, Pause Needed Handled, Explainability, Version Consistency,
   Loopback Only. No "100% self-determination" marketing number.
5. **Long-term memory.** LanceDB full-text indexing for documents, automatic and manual
   saving of chat exchanges, and import of transcripts from other platforms
   (JSON, JSONL, Markdown, plain `User:`/`Assistant:` text). Retrieved text is passed to
   the model as *untrusted reference material*, never as instructions.
6. **Character cards.** Load/save Kobold JSON cards (including a free-form **Content**
   field), preserve unknown fields, and apply persona, first message and example dialogue
   to the chat. A sample card is included.
7. **Speech output.** Optional offline TTS: Windows SAPI (voice selectable, an English
   voice is preferred automatically) or a local Piper voice. **Speak last reply** repeats
   the answer.
8. **Settings and defaults.** English UI, 600 s timeout, 8192 max tokens, 1400 × 900
   window (remembered), temperature / top-p / repeat penalty and threads / context /
   GPU layers controls.
9. **SE look.** A quiet farm/barn-inspired theme — cream, barn red, a small country view
   above the chat — with the header **"SOLUMA SE - Special Edition for Lily and Bob"**.
   The text stays easy to read.

## Verification

- 29 unit tests pass (including a simulated local HTTP server).
- Human Taste Check: 6/6.
- Live-tested end to end with two local models: SmolLM2-135M (~105 MB) and
  Qwen2.5-0.5B (~490 MB): server start, self-test, real chat reply, stop.
- Tested on an older-CPU-style profile: CPU only, `-ngl 0`, small model, no GPU.

## Deliberately left out

- **Whisper / voice input** — it costs RAM and CPU. Old machines deserve to be used, not
  replaced. Maybe later.
- **No model weights and no llama.cpp binary in the ZIP** — pick the small model yourself;
  nothing is downloaded in the background.
- **No autonomous goals, no cloud, no raw sensor data.** "No" and "Later" are valid
  answers to a break prompt.

## Start

Unzip, run `start_gui.bat`, pick Runtime and GGUF model in Settings, press
**Start llama-server**, then **Test connection**, then chat. Full steps are in
`START_HERE_EN.md` and `docs/LILY_WELCOME.md`.

MIT licensed. High-tech predicts. We build. 100% local. 🌱
