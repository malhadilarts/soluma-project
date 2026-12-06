"""Explicit, non-destructive local text indexing."""
import argparse
from pathlib import Path

def main():
    p=argparse.ArgumentParser(); p.add_argument('source',type=Path); p.add_argument('--db',type=Path,default=Path(__file__).resolve().parent/'lance_db'); p.add_argument('--replace',action='store_true'); a=p.parse_args()
    if not a.source.is_dir(): p.error('Source directory missing')
    rows=[]
    for f in sorted(a.source.rglob('*')):
        if f.is_symlink() or not f.is_file() or f.suffix.lower() not in ('.py','.md','.txt') or any(x.startswith('.') or x in ('lance_db','__pycache__','venv','node_modules') for x in f.relative_to(a.source).parts) or f.stat().st_size>200000: continue
        words=f.read_text(encoding='utf-8',errors='replace').split()
        for i in range(0,len(words),250): rows.append({'source':str(f.relative_to(a.source)),'text':' '.join(words[i:i+250])})
    if not rows: p.error('No eligible text found; database unchanged')
    import lancedb
    db=lancedb.connect(str(a.db)); table=db.create_table('soluma_memory',data=rows,mode='overwrite' if a.replace else 'create'); table.create_fts_index('text'); print(f'Indexed {len(rows)} chunks')
if __name__=='__main__': main()
