# Implementierungsnotizen zu v0.2.0

## Woher die Bausteine kommen

| Teil | Quelle | Was geändert wurde |
|---|---|---|
| Lokale HTTP-Brücke (`soluma/bridge.py`) | PR #13 (`v0.1.8-rc1`) | Loopback-Zwang, Proxy/Redirect-Sperre, Modellauswahl, Self-Test, unvertrauenswürdiges Memory, `history` für den Chatverlauf, klare Fehlermeldungen |
| Pause & Aktivität (`soluma/sensor.py`) | PR #11 (`fix/v0.1.8-cleanup`) | Umgebaut als `ActivityMonitor`-Klasse, atomisches Schreiben der Statusdatei, `snooze()`/`reset()` für echte menschliche Antworten, Whitelist statt beliebiger Felder |
| Memory (`soluma/memory.py`) | PR #13 (`ingest_memory.py`) | Nicht-destruktiv per Default, explizites `--replace`, FTS-Suche mit Fallback |
| Human Taste Check (`soluma/checks.py`) | PR #11 | Statt Source-Grep jetzt sechs ausführbare Prüfungen, die scheitern können; keine „100 %"-Werbung |
| CLI (`soluma/cli.py`) | PR #13 + #11 | Ein Entry-Point für Chat, Self-Test, Sensor, Indexierung, Prüfliste und `--start-server` |
| Server-Start (`soluma/server.py`) | neu | llama-server als Kindprozess aus GUI/CLI starten, Loopback-Readiness prüfen, Logdatei, sauberes Stoppen |
| GUI (`soluma/gui.py`) | neu | Englische Tkinter-Oberfläche mit Chat- und Character-Tab, Worker-Threads, Start/Stop des lokalen Servers, Pause-Frage mit drei gültigen Antworten |
| Standardwerte (`soluma/defaults.py`) | neu | 600 s Timeout, 8192 Token, Fenster 1400×900, Sampling- und Runtime-Regler |
| Charaktere (`soluma/character.py`) | neu | Kobold-JSON-Karten laden/speichern inkl. Content-Feld, unbekannte Felder bleiben erhalten |
| Sprache (`soluma/speech.py`) | neu | Offline-TTS über Windows-SAPI oder optionales lokales Piper-Modell; Sprachausgabe als nächstes geplant |
| Langzeit-Memory (`soluma/memory.py`) | erweitert | `chat_memory`-Tabelle, Auto-Save, manuelles Speichern und Import von JSON/JSONL/Markdown/TXT-Gesprächen |

Der alte `main`-Branch bleibt unangetastet im Git-Verlauf erhalten.

## Bewusst gekennzeichnet

- **Kein Modell im Repo.** Die App spricht mit einem lokal gestarteten llama.cpp-Server.
  Wo kein Server läuft, gibt es keinen stillen Stub-Fallback, sondern eine Fehlermeldung.
- **Timer-Fallback.** Ohne `pynput` zählt der Sensor nur die Sitzungszeit und schreibt
  `activity_source: timer-fallback (...)` sowie einen Hinweis im Chatfenster. Das ist
  eine Simulation und wird als solche benannt.
- **Self-Test ≠ Modellidentität.** Er prüft nur, dass ein lokaler Endpunkt das Wort
  SOLUMA zurückgibt. Er beweist nicht, welches Modell tatsächlich geladen ist.
- **Human Taste Check ≠ Benchmark.** Er ist eine Prüfliste für Selbstbestimmung,
  kein Vergleich mit TasteVal und keine Aussage über Antwortqualität.
- **Keine autonomen Ziele.** `read_context()` lässt fremde Zielfelder gar nicht erst
  in den Zustand; der System-Prompt verbietet eigene Ziele; die GUI hat keine
  „Ziel setzen"-Funktion.

## Verifikation

- `python -m unittest discover -s tests -v` — 15 Tests mit simuliertem HTTP-Server.
- `python -m soluma.cli --checks` — 6/6 Prüfungen.
- Live-Test: llama.cpp CPU-Binary + `qwen2.5-0.5b-instruct-q4_k_m.gguf` auf
  `127.0.0.1:8080`, anschließend CLI-Self-Test, echte Chat-Antwort und GUI-Start.
