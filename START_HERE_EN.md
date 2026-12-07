# SOLUMA v0.2.0 — Start here (EN)

A working local app with an integrated llama.cpp launcher, character cards, offline
speech, long-term memory and chat import. Model and runtime are not in the repo.

## 1. Runtime and model (once)

- llama.cpp CPU binary: <https://github.com/ggml-org/llama.cpp/releases> →
  `llama-*-bin-win-cpu-x64.zip`, extract it.
- GGUF model, e.g. `SmolLM2-135M-Instruct-Q4_K_M.gguf` (~105 MB, quick demo) or
  `qwen2.5-0.5b-instruct-q4_k_m.gguf` (~490 MB).

## 2. Start

```powershell
cd soluma-app
pip install -r requirements.txt
pip install -r requirements-memory.txt
python -m soluma.gui
```

`start_gui.bat` does this in a virtual environment automatically. The window opens at
1400 × 900; timeout defaults to 600 s and max tokens to 8192.

## 3. Connect

In **Settings**: **Runtime** → Browse... → `llama-server.exe`, **GGUF model** →
Browse... → the `.gguf` file, **Start llama-server**, wait for `running (PID ...)`,
then **Test connection**. Chat in the **Chat** tab (Enter = send).

Adjust **Temperature / Top-p / Repeat penalty** for response style and **Threads /
Context / GPU layers** for the server start. Settings and window size are remembered.

## 4. Character cards

Open the **Character card** tab: **Load card...** (Kobold JSON), edit Name,
Description, Scenario, First message, Example dialogue and **Content**, then
**Save card...** and **Apply to chat**. Unknown card fields are preserved.

## 5. Speech

Enable **Speak replies (TTS)**. Engine `sapi` uses the Windows voice already installed;
`piper` needs a local `.onnx` voice model (set Piper exe and Piper voice).
Use **SAPI voice** / **Refresh voices** to pick a specific voice — an English one is
selected automatically on first run. **Speak last reply** repeats the answer. Voice input
is planned.

## 6. Memory and import

Enable **Use local memory** and **Auto-save chat**, or use **Save chat** manually.
**Import chat...** reads Markdown/JSON/JSONL/TXT transcripts. In the CLI:

```bash
python -m soluma.cli --import-chat ./old_chat.json --db ./local_memory
python -m soluma.cli --task "What is in my notes?" --memory --db ./local_memory
```

## 7. Verify

```powershell
python -m unittest discover -s tests -v
python -m soluma.cli --checks
```

On an older PC, use the 135M GGUF (~105 MB), set Threads 4, Context 2048,
GPU layers 0, and leave memory/TTS off until needed. No GPU and no new hardware
required; the timeout of 600 s covers slow CPUs. High-tech predicts. We build. 100% local.
