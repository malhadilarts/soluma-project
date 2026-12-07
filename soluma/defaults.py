"""One source of truth for the app defaults."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DEFAULTS = {
    "base_url": "http://127.0.0.1:8080/v1",
    "model": "",
    "runtime": "",
    "model_file": "",
    "timeout": 600,
    "max_tokens": 8192,
    "temperature": 0.2,
    "top_p": 0.9,
    "repeat_penalty": 1.1,
    "threads": 6,
    "context": 4096,
    "gpu_layers": 0,
    "memory": False,
    "auto_memory": True,
    "db": str(ROOT / "local_memory"),
    "sensor": True,
    "tts": False,
    "tts_engine": "sapi",
    "tts_voice": "",
    "tts_rate": 180,
    "piper_exe": "",
    "piper_model": "",
    "character_path": "",
    "window_width": 1400,
    "window_height": 900,
}
