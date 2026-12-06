# SOLUMA 0.1.8-rc1 | Lokale Inferenz
Python 3.10+ und separat installierter kompatibler Modellserver. Keine zusätzlichen Python-Pakete für reine Inferenz.

1. Runtime von https://github.com/ggml-org/llama.cpp/releases beziehen. In PowerShell im Runtime-Verzeichnis:
```powershell
.\llama-server.exe -m "C:\models\your-model.gguf" -t 6 -c 2048 -ngl 0 --host 127.0.0.1 --port 8080
```
Linux: ./llama-server und tatsächlichen Modellpfad verwenden. Laden abwarten. BitNet kann eine spezielle Runtime oder einen Adapter benötigen.
2. Zweites Terminal im SOLUMA-Branch-Ordner:
```
python main.py --version
python main.py --self-test --base-url http://127.0.0.1:8080/v1
python main.py --task "Hallo SOLUMA" --base-url http://127.0.0.1:8080/v1
```
API benötigt /v1/models und /v1/chat/completions. Ohne URL werden Ports 8080, 1234, 11434 geprüft. Explizite URL empfohlen. Bei mehreren Modellen --model MODELL_ID. Nur Loopback-HTTP ohne Proxy oder Weiterleitung. Server muss lokal rechnen. Bei langsamer CPU --timeout erhöhen.
3. Optionales Gedächtnis mit neuer Datenbank:
```
python -m pip install -r requirements-memory.txt
python ingest_memory.py . --db rc1_memory
python main.py --task "SOLUMA" --memory --db rc1_memory
```
Nur gewünschte Dateien indexieren. --replace nur nach Sicherung. --memory-only sucht ohne Inferenz. Alter Sensor simuliert Timer.
4. python -m unittest -v test_bridge prüft simulierten HTTP-Server. Reale GGUF-, Windows- und LanceDB-Tests offen. Kein stiller Stub-Fallback. Modellname, Runtime-Version, OS und Fehler ohne Geheimnisse melden.
