# SOLUMA v0.2.0 — Start hier (DE)

Eine funktionierende lokale App. **Modell und Runtime sind nicht im Repo** und müssen
einmalig heruntergeladen werden. Alles andere läuft offline auf deinem Rechner.

## 1. Runtime und Modell (einmalig)

- llama.cpp CPU-Binary: <https://github.com/ggml-org/llama.cpp/releases> →
  `llama-*-bin-win-cpu-x64.zip` herunterladen und entpacken.
- GGUF-Modell, z. B. <https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF> →
  `qwen2.5-0.5b-instruct-q4_k_m.gguf` (~490 MB).

## 2. App starten

```powershell
cd soluma-app
pip install -r requirements.txt
python -m soluma.gui
```

Unter Windows geht auch `start_gui.bat` (erstellt `.venv` automatisch).
Die Oberfläche ist auf Englisch.

## 3. llama-server aus der App starten

In **Settings**: **Runtime** → **Browse...** → `llama-server.exe` wählen,
**GGUF model** → **Browse...** → `.gguf` wählen, dann **Start llama-server** klicken.
Die Statuszeile zeigt `Loading local model...` und danach `llama-server running (PID ...)`.
Das Server-Log liegt in `llama_server.log`. Danach **Test connection** klicken und chatten.

**Stop llama-server** beendet den Prozess; beim Schließen der App passiert das automatisch.
Wer den Server schon separat laufen hat, lässt Runtime/GGUF leer und setzt nur die
**Server URL** (Standard `http://127.0.0.1:8080/v1`).

Manuell statt über die App geht auch:

```powershell
.\llama-server.exe -m "C:\models\qwen2.5-0.5b-instruct-q4_k_m.gguf" -t 6 -c 2048 -ngl 0 --host 127.0.0.1 --port 8080
```

## 4. Pausen und Aktivität

Mit installiertem `pynput` reagiert SOLUMA auf echte Maus-/Tastaturaktivität
(nur Zähler, keine Rohdaten). Nach ~50 Minuten fragt sie, nach ~60 Minuten deutlicher.
**Du entscheidest** mit „Ja, 5 Min Pause", „Nein, weiter" oder „Später entscheiden".
Ohne `pynput` läuft eine Timer-Simulation, die in der Statuszeile als solche gekennzeichnet ist.
Zum Ausprobieren: **Pause-Test (Simulation)**.

## 5. Optional: Gedächtnis

```powershell
pip install -r requirements-memory.txt
python -m soluma.cli --ingest ./src --db ./local_memory
python -m soluma.cli --task "Was steht in meinen Notizen?" --memory --db ./local_memory
```

In der GUI: Checkbox „Lokales Memory nutzen" und **Indexieren...**.

## 6. Prüfen und testen

```powershell
python -m soluma.cli --checks
python -m unittest discover -s tests -v
```

Der Self-Test prüft nur, ob ein lokaler Endpunkt antwortet — nicht die Modellidentität.
Der Human Taste Check ist eine Prüfliste, die scheitern darf, kein Benchmark.

## Headless statt GUI

```powershell
python -m soluma.cli --start-sensor
python -m soluma.cli --task "Hallo SOLUMA" --base-url http://127.0.0.1:8080/v1
```

## 7. Neu: Charaktere, Sprache, Langzeit-Memory

- **Character card**-Tab: Kobold-JSON-Karten laden/speichern, Felder inklusive **Content**
  bearbeiten und mit **Apply to chat** übernehmen. Unbekannte Felder bleiben erhalten.
- **Sprachausgabe**: **Speak replies (TTS)** aktivieren; `sapi` nutzt die vorhandene
  Windows-Stimme, `piper` eine lokale `.onnx`-Stimme. Über **SAPI voice** /
  **Refresh voices** lässt sich eine bestimmte Stimme wählen (beim ersten Start wird
  automatisch eine englische bevorzugt). **Speak last reply** wiederholt die letzte
  Antwort. Spracheingabe (Whisper) ist geplant.
- **Langzeit-Memory**: **Auto-save chat** speichert jeden Austausch automatisch in
  LanceDB; **Save chat** speichert manuell. **Import chat...** übernimmt Gespräche aus
  JSON/JSONL/Markdown/TXT anderer Plattformen.
- Standardwerte: Timeout **600 s**, Max Tokens **8192**, Fenster **1400 × 900**;
  Sampling (Temperature, Top-p, Repeat penalty) und Runtime (Threads, Context,
  GPU layers) sind einstellbar.

Auf älteren Rechnern: 135M-GGUF (~105 MB) nehmen, Threads 4, Context 2048,
GPU layers 0, Memory/TTS erst bei Bedarf aktivieren. Kein GPU, kein Neukauf nötig;
die 600 s Timeout fangen langsame CPUs ab.

High-tech predicts. We build. 100 % lokal.
