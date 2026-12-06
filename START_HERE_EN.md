# SOLUMA 0.1.8-rc1 | Local inference preview
Python 3.10+ and a separately installed compatible inference server are required. No extra Python packages for inference alone.

1. Download a compatible runtime from https://github.com/ggml-org/llama.cpp/releases. Start it in its directory (Windows PowerShell):
```powershell
.\llama-server.exe -m "C:\models\your-model.gguf" -t 6 -c 2048 -ngl 0 --host 127.0.0.1 --port 8080
```
Linux: use ./llama-server and your actual model path. Wait for loading. BitNet variants may require https://github.com/microsoft/BitNet or an adapter. GGUF alone does not guarantee compatibility.
2. In a second terminal in the SOLUMA branch folder:
```
python main.py --version
python main.py --self-test --base-url http://127.0.0.1:8080/v1
python main.py --task "Hello SOLUMA" --base-url http://127.0.0.1:8080/v1
```
The API must support /v1/models and /v1/chat/completions. Without URL, probes ports 8080, 1234, 11434. Prefer explicit URL; use --model MODEL_ID if multiple models. Only loopback HTTP; no redirects or proxies. The server itself must run locally. Use --timeout for slow CPUs.
3. Optional memory: choose a fresh database path to preserve legacy data.
```
python -m pip install -r requirements-memory.txt
python ingest_memory.py . --db rc1_memory
python main.py --task "SOLUMA" --memory --db rc1_memory
```
Index only intended files; use --replace only after backup. --memory-only retrieves without inference. Legacy sensor is a simulated timer.
4. Run python -m unittest -v test_bridge for mock HTTP tests. Real GGUF, Windows and LanceDB tests pending. No silent stub fallback. Report model filename, runtime version, OS and errors without secrets.
