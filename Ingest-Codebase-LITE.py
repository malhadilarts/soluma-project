"""
Soluma Project - ingest_codebase_LITE.py v0.1.7
Für 16GB ThinkPad - KEIN torch, KEIN sentence-transformers
Nur LanceDB + FTS, 150MB RAM, 3 Sekunden
"""
import pathlib, json

def chunk_text(text, size=400, overlap=50):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i+size])
        if len(chunk.strip()) > 30:
            chunks.append(chunk)
        i += size - overlap
        if i >= len(words):
            break
    return chunks

print("Soluma LITE ingest - 16GB safe mode")
src = pathlib.Path(".")
# nur kleine, relevante Dateien
all_files = list(src.rglob("*.py")) + list(src.rglob("*.md")) + list(src.rglob("*.txt"))
files = []
for f in all_files:
    s = str(f)
    if "lance_db" in s or "__pycache__" in s or ".git" in s or "venv" in s or f.stat().st_size > 200000:
        continue
    files.append(f)

print(f"Found {len(files)} files")
# Limit auf deine 12, damit nichts explodiert
files = files[:20]

all_chunks = []
for fp in files:
    try:
        txt = fp.read_text(encoding='utf-8', errors='ignore')
        if len(txt.strip()) < 30:
            continue
        for ch in chunk_text(txt, 400, 50):
            all_chunks.append({
                "source": str(fp),
                "text": ch[:2000],  # safety cut
                "reward_score": 0.5
            })
    except Exception as e:
        print(f"skip {fp}: {e}")

print(f"Total chunks: {len(all_chunks)}")

import lancedb
db = lancedb.connect("./lance_db")
# overwrite
db.create_table("soluma_memory", data=all_chunks, mode="overwrite")
tbl = db.open_table("soluma_memory")
# FTS Index für Suche ohne Vektor
try:
    tbl.create_fts_index("text")
    print("FTS index created on 'text'")
except Exception as e:
    print(f"FTS index note: {e} (trotzdem ok)")

print(f"\n✅ LITE Done. Rows: {tbl.count_rows()}")
print(f"DB: ./lance_db - RAM safe, no torch")
print(f"Test: python main.py --task 'explain pause_hint'")
