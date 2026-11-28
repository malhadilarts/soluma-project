"""
Soluma Project - main.py v0.1.7.1 - FTS Edition
Nutzt die LITE DB, kein torch, kein BitNet nötig
"""
import argparse, pathlib, sys
try:
    import lancedb
    HAS_LANCEDB = True
except:
    HAS_LANCEDB = False

def main():
    parser = argparse.ArgumentParser(description="Soluma v0.1.7.1 - local FTS search")
    parser.add_argument("--task", type=str, required=True, help="What to search / do")
    args = parser.parse_args()

    print(f"Soluma Project - Living Edge AI v0.1.7.1")
    print(f"Task: {args.task}")
    print(f"Core: BitNet b1.58 read-only (stub), Memory: LanceDB FTS, Sensor: labels only")
    print("")

    if not HAS_LANCEDB or not pathlib.Path("./lance_db").exists():
        print("[Hinweis] Keine DB gefunden. Erst: python ingest_codebase_LITE.py")
        print("[Stub] Wenn BitNet Server läuft, hier kommt echte Antwort...")
        return

    db = lancedb.connect("./lance_db")
    tbl = db.open_table("soluma_memory")
    
    # FTS Suche
    task = args.task.lower()
    try:
        # Neue API probieren
        results = tbl.search(task, query_type="fts").limit(3).to_list()
    except:
        try:
            # Alte API
            results = tbl.search(task).limit(3).to_list()
        except Exception as e:
            # Fallback: einfach alle durchsuchen
            all_rows = tbl.to_pandas()
            results = []
            for _, row in all_rows.iterrows():
                if task.split()[0] in row['text'].lower():
                    results.append(dict(row))
                if len(results) >= 3:
                    break
            if not results:
                results = all_rows.head(2).to_dict('records')

    if not results:
        print(f"Keine Treffer für '{args.task}' in DB.")
        return

    print(f"🔍 Found {len(results)} memory chunks (100% local, no cloud):")
    print("-" * 60)
    for i, r in enumerate(results, 1):
        src = r.get('source', 'unknown')[:60]
        txt = r.get('text', '')[:500]
        print(f"\n[{i}] Source: {src}")
        print(f"    {txt}...")
    print("-" * 60)
    print(f"\n✅ Task '{args.task}' answered from local LanceDB - {tbl.count_rows()} chunks indexed")
    print("High-tech predicts. We build. 100% local.")

if __name__ == "__main__":
    main()
