# ingest_codebase_LITE.py - für 16GB ThinkPad, kein torch
import pathlib, json, argparse

def chunk_text(text, size=400):
    words = text.split()
    out = []
    for i in range(0, len(words), size):
        ch = " ".join(words[i:i+size])
        if len(ch.strip()) > 30:
            out.append(ch)
    return out

src = pathlib.Path(".")
files = list(src.rglob("*.py")) + list(src.rglob("*.md"))
files = [f for f in files if "lance_db" not in str(f) and "__pycache__" not in str(f) and ".git" not in str(f) and f.stat().st_size < 200000]

all_chunks = []
for fp in files[:12]: # nur deine 12 Files
    try:
        txt = fp.read_text(encoding='utf-8', errors='ignore')
        for ch in chunk_text(txt):
            all_chunks.append({"source": str(fp), "text": ch})
    except: pass

# LanceDB ohne Vector
import lancedb
db = lancedb.connect("./lance_db")
db.create_table("soluma_memory", data=all_chunks, mode="overwrite")
# FTS Index
tbl = db.open_table("soluma_memory")
tbl.create_fts_index("text")

print(f"✅ LITE Done: {tbl.count_rows()} chunks, 12 files")
print(f"Kein RAM-Fresser, kein Model. FTS ready.")