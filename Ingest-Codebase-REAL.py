"""
Soluma Project - ingest_codebase.py v0.1.7 REAL - LanceDB + MiniLM
Real implementation of Issue #1
"""
import argparse, pathlib, json, hashlib
from typing import List

try:
    import lancedb
    from sentence_transformers import SentenceTransformer
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    print("Missing deps. Install: pip install lancedb sentence-transformers")
    print("Falling back to stub mode...")

def chunk_text(text: str, chunk_size=500, overlap=50) -> List[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if len(chunk.strip()) > 20:
            chunks.append(chunk)
        start = end - overlap
        if start >= len(words):
            break
    return chunks

def main():
    parser = argparse.ArgumentParser(description="Soluma ingest - real LanceDB")
    parser.add_argument("path", type=str, help="Path to codebase folder")
    parser.add_argument("--db", type=str, default="./lance_db", help="LanceDB path")
    args = parser.parse_args()

    src_path = pathlib.Path(args.path)
    if not src_path.exists():
        print(f"Path not found: {src_path}")
        return

    files = list(src_path.rglob("*.py")) + list(src_path.rglob("*.md")) + list(src_path.rglob("*.txt"))
    # filter out venv, __pycache__, lance_db
    files = [f for f in files if "lance_db" not in str(f) and "__pycache__" not in str(f) and ".git" not in str(f)]
    
    print(f"Found {len(files)} files in {src_path}")

    all_chunks = []
    for fp in files:
        try:
            text = fp.read_text(encoding='utf-8', errors='ignore')
            if len(text.strip()) < 50:
                continue
            chunks = chunk_text(text, 500, 50)
            for ch in chunks:
                all_chunks.append({
                    "source": str(fp),
                    "text": ch,
                    "hash": hashlib.md5(ch.encode()).hexdigest()[:12],
                    "reward_score": 0.5  # default, will be updated by human feedback
                })
        except Exception as e:
            print(f"skip {fp}: {e}")

    print(f"Total chunks: {len(all_chunks)}")

    if not HAS_DEPS:
        # stub save as json
        pathlib.Path("memory_stub.json").write_text(json.dumps(all_chunks[:10], indent=2))
        print("Stub saved to memory_stub.json (install deps for real DB)")
        return

    # Real LanceDB
    print("Loading embedding model all-MiniLM-L6-v2 (first time ~80MB download)...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    print(f"Embedding {len(all_chunks)} chunks...")
    texts = [c["text"] for c in all_chunks]
    embeddings = model.encode(texts, show_progress_bar=True)
    
    # Add embedding to dict
    for i, emb in enumerate(embeddings):
        all_chunks[i]["vector"] = emb.tolist()
        all_chunks[i]["embedding_model"] = "all-MiniLM-L6-v2"

    # LanceDB
    db = lancedb.connect(args.db)
    # Create or overwrite table
    table_name = "soluma_memory"
    try:
        # if exists, add data
        tbl = db.open_table(table_name)
        tbl.add(all_chunks)
        print(f"Added {len(all_chunks)} to existing table {table_name}")
    except:
        tbl = db.create_table(table_name, data=all_chunks, mode="overwrite")
        print(f"Created new table {table_name}")

    print(f"\n✅ Done. Total rows in DB: {tbl.count_rows()}")
    print(f"DB path: {args.db}")
    print(f"Try: python main.py --task 'search in my codebase'")

if __name__ == "__main__":
    main()
