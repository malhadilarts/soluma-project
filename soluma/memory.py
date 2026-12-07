"""Optional local memory: full-text chunks and long-term chat history in LanceDB.

No embeddings, no model download, no cloud. LanceDB is imported lazily so the
chat app runs without it; install requirements-memory.txt to enable memory.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

DOC_TABLE = "soluma_memory"
CHAT_TABLE = "chat_memory"
EXCLUDED_PARTS = {
    "lance_db",
    "local_memory",
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "soluma-runtime",
    "soluma-models",
}
SUFFIXES = {".py", ".md", ".txt"}


def chunk_text(text: str, size: int = 400) -> list[str]:
    words = text.split()
    return [
        " ".join(words[i : i + size])
        for i in range(0, len(words), size)
        if len(" ".join(words[i : i + size]).strip()) > 30
    ]


def iter_files(source: Path):
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        if path.suffix.lower() not in SUFFIXES:
            continue
        if any(part.startswith(".") or part in EXCLUDED_PARTS for part in path.relative_to(source).parts):
            continue
        if path.stat().st_size > 200_000:
            continue
        yield path


def _require_lancedb():
    try:
        import lancedb
    except ImportError as exc:
        raise RuntimeError(
            "LanceDB is not installed. Run: pip install -r requirements-memory.txt"
        ) from exc
    return lancedb


def ingest(source: Path | str, db_path: Path | str, replace: bool = False) -> int:
    """Index text files into a local FTS table. Returns the chunk count."""
    lancedb = _require_lancedb()
    source = Path(source)
    db_path = Path(db_path)
    if not source.is_dir():
        raise ValueError(f"Source directory missing: {source}")

    rows: list[dict] = []
    for path in iter_files(source):
        text = path.read_text(encoding="utf-8", errors="replace")
        for chunk in chunk_text(text):
            rows.append({"source": str(path.relative_to(source)), "text": chunk})
    if not rows:
        raise ValueError("No eligible text found; database unchanged")

    db = lancedb.connect(str(db_path))
    table = db.create_table(
        DOC_TABLE, data=rows, mode="overwrite" if replace else "create"
    )
    _ensure_fts(table)
    return len(rows)


def _ensure_fts(table) -> None:
    try:
        table.create_fts_index("text")
    except Exception:
        pass  # LanceDB APIs differ between versions; plain search still works


def append_chat(db_path: Path | str, turns: list[dict], session: str = "chat") -> int:
    """Append conversation turns to long-term memory; returns row count.

    User and assistant turns are grouped into one row per exchange so retrieval
    returns usable context rather than isolated sentences.
    """
    lancedb = _require_lancedb()
    groups: list[str] = []
    pending: list[str] = []
    for turn in turns:
        role = turn.get("role")
        content = str(turn.get("content", "")).strip()
        if role not in ("user", "assistant") or not content:
            continue
        label = "User" if role == "user" else "SOLUMA"
        pending.append(f"{label}: {content}")
        if role == "assistant":
            groups.append("\n".join(pending))
            pending = []
    if pending:
        groups.append("\n".join(pending))
    if not groups:
        return 0

    now = datetime.now().isoformat(timespec="seconds")
    rows = [
        {"source": session, "text": group, "timestamp": now, "kind": "chat"}
        for group in groups
    ]
    db = lancedb.connect(str(Path(db_path)))
    try:
        table = db.open_table(CHAT_TABLE)
        table.add(rows)
    except Exception:
        table = db.create_table(CHAT_TABLE, data=rows)
        _ensure_fts(table)
    return len(rows)


def retrieve(task: str, db_path: Path | str, limit: int = 3) -> str:
    """Search document and chat memory; return untrusted reference text."""
    lancedb = _require_lancedb()
    db_path = Path(db_path)
    if not db_path.is_dir():
        raise ValueError(f"Memory DB missing: {db_path}. Run ingest or save a chat first.")
    db = lancedb.connect(str(db_path))
    found: list[str] = []
    for name in (DOC_TABLE, CHAT_TABLE):
        try:
            table = db.open_table(name)
        except Exception:
            continue
        try:
            rows = table.search(task, query_type="fts").limit(limit).to_list()
        except Exception:
            rows = table.search(task).limit(limit).to_list()
        for row in rows:
            source = str(row.get("source", "?"))[:120]
            stamp = str(row.get("timestamp", ""))[:19]
            prefix = f"{source} ({stamp})" if stamp else source
            found.append(f"{prefix}: {str(row.get('text', ''))[:1200]}")
        if len(found) >= limit:
            break
    return "\n".join(found[:limit])


# ---------- import of chats from other platforms ----------

MARKDOWN_ROLES = {"user", "assistant", "soluma", "you", "du", "human", "ai"}
PLAIN_ROLE = re.compile(
    r"^\s*(you|user|human|du|soluma|assistant|ai)\s*:\s*(.*)$", re.IGNORECASE | re.MULTILINE
)


def _role_from_text(value: str) -> str | None:
    low = value.lower()
    if low in ("user", "you", "human", "du"):
        return "user"
    if low in ("assistant", "soluma", "ai"):
        return "assistant"
    return None


def _json_turns(data) -> list[dict]:
    turns: list[dict] = []

    def walk(node) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            role = node.get("role")
            if isinstance(role, str):
                role = _role_from_text(role.replace("assistant", "assistant"))
            if role is None and isinstance(node.get("author"), dict):
                role = _role_from_text(str(node["author"].get("role", "")))
            content = node.get("content")
            if isinstance(content, dict) and isinstance(content.get("parts"), list):
                content = content["parts"]
            if isinstance(content, list):
                parts = []
                for part in content:
                    if isinstance(part, str):
                        parts.append(part)
                    elif isinstance(part, dict) and isinstance(part.get("text"), str):
                        parts.append(part["text"])
                content = "\n".join(parts)
            if role and isinstance(content, str) and content.strip():
                turns.append({"role": role, "content": content.strip()})
            for value in node.values():
                walk(value)

    walk(data)
    return turns


def parse_chat_text(text: str, source: str = "") -> list[dict]:
    """Parse Markdown, JSON, JSONL or plain 'Role: text' transcripts."""
    stripped = text.strip()
    if not stripped:
        return []
    if stripped.startswith(("{", "[")):
        try:
            turns = _json_turns(json.loads(stripped))
        except (ValueError, json.JSONDecodeError):
            turns = []
        if turns:
            return turns

    turns: list[dict] = []
    current_role: str | None = None
    buffer: list[str] = []
    for line in text.splitlines():
        header = line.strip()
        is_header = False
        if header.startswith("##"):
            cleaned = re.sub(r"[^\w\s]", " ", header.lstrip("#")).strip().lower()
            role = _role_from_text(cleaned)
            if role:
                is_header = True
        else:
            role = None
        if is_header:
            if current_role and buffer:
                turns.append({"role": current_role, "content": "\n".join(buffer).strip()})
            current_role, buffer = role, []
        elif current_role:
            buffer.append(line)
    if current_role and buffer:
        turns.append({"role": current_role, "content": "\n".join(buffer).strip()})
    if turns:
        return turns

    for match in PLAIN_ROLE.finditer(text):
        role = _role_from_text(match.group(1))
        if role and match.group(2).strip():
            turns.append({"role": role, "content": match.group(2).strip()})
    return turns


def import_chat_files(paths: list[Path | str], db_path: Path | str) -> int:
    """Import transcripts from other platforms into long-term chat memory."""
    total = 0
    now = datetime.now().isoformat(timespec="seconds")
    for raw in paths:
        path = Path(raw)
        text = path.read_text(encoding="utf-8", errors="replace")
        turns = parse_chat_text(text, str(path))
        if not turns:
            continue
        lancedb = _require_lancedb()
        db = lancedb.connect(str(Path(db_path)))
        groups: list[str] = []
        pending: list[str] = []
        for turn in turns:
            label = "User" if turn["role"] == "user" else "SOLUMA"
            pending.append(f"{label}: {turn['content']}")
            if turn["role"] == "assistant":
                groups.append("\n".join(pending))
                pending = []
        if pending:
            groups.append("\n".join(pending))
        rows = [
            {"source": f"import/{path.name}", "text": group, "timestamp": now, "kind": "import"}
            for group in groups
        ]
        try:
            table = db.open_table(CHAT_TABLE)
            table.add(rows)
        except Exception:
            table = db.create_table(CHAT_TABLE, data=rows)
            _ensure_fts(table)
        total += len(rows)
    if not total:
        raise ValueError("No readable chat turns found in the selected files")
    return total
