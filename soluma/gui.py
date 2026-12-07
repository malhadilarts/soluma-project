"""Tkinter desktop app for SOLUMA.

Local model server, local memory, character cards, optional offline speech and
a break prompt the human always answers. Model and speech work runs in worker
threads so the UI stays responsive.
"""

from __future__ import annotations

import json
import os
import queue
import re
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, scrolledtext, ttk
from urllib.parse import urlsplit

# Use physical pixels instead of a scaled virtual canvas on Windows.
if sys.platform == "win32":
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

from soluma import __version__
from soluma.bridge import discover, self_test, self_test_passed
from soluma.character import CharacterCard, load as load_card, save as save_card
from soluma.defaults import DEFAULTS, ROOT
from soluma.memory import append_chat, import_chat_files, ingest, retrieve
from soluma.sensor import ActivityMonitor, pause_message
from soluma.server import ServerManager
from soluma.speech import list_sapi_voices, preferred_voice, speak

APP_VERSION = __version__
SETTINGS_PATH = ROOT / "soluma_settings.json"
STATE_PATH = ROOT / "sensor_context.json"
CARD_FIELDS = ("description", "scenario", "first_mes", "mes_example", "content")


class SolumaApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"SOLUMA SE {APP_VERSION} - for Lily and Bob")
        self.settings = self._load_settings()
        width = self._clamp(self.settings.get("window_width", DEFAULTS["window_width"]), 700, self.winfo_screenwidth() - 40)
        height = self._clamp(self.settings.get("window_height", DEFAULTS["window_height"]), 520, self.winfo_screenheight() - 80)
        self.geometry(f"{width}x{height}+20+20")
        self.minsize(760, 560)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.queue: queue.Queue = queue.Queue()
        self.busy = False
        self.bridge = None
        self.model: str | None = None
        self.history: list[dict] = []
        self.monitor: ActivityMonitor | None = None
        self.server = ServerManager(ROOT)
        self.character: CharacterCard | None = None
        self.last_answer = ""
        self._sensor_counter = 0
        self._prompted_hint = "none"
        self._active_pause: str | None = None

        self._build_ui()
        self._apply_settings()
        self.update_idletasks()
        self._draw_landscape()
        self._log("system", f"SOLUMA {APP_VERSION} - 100% local. No cloud, no autonomous goals.")
        self._log("system", "Start llama-server here or connect to an already running one.")
        self.after(200, self._poll_queue)
        self.after(1000, self._ui_tick)

    @staticmethod
    def _clamp(value, low: int, high: int) -> int:
        try:
            return max(low, min(int(value), high))
        except (TypeError, ValueError):
            return low

    # ---------- UI ----------
    def _build_ui(self) -> None:
        self.configure(bg="#FAF3E0")
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(".", background="#FAF3E0", foreground="#3E2F1C")
        style.configure("TFrame", background="#FAF3E0")
        style.configure("TLabelFrame", background="#FAF3E0", foreground="#7A3B2E")
        style.configure("TLabel", background="#FAF3E0", foreground="#3E2F1C")
        style.configure("TButton", background="#E8D5A8", foreground="#3E2F1C")
        style.map("TButton", background=[("active", "#D8BE86"), ("disabled", "#E8E0CE")])
        style.configure("TEntry", fieldbackground="#FFFDF7", foreground="#3E2F1C")
        style.configure("TCombobox", fieldbackground="#FFFDF7", foreground="#3E2F1C")
        style.configure("TNotebook", background="#FAF3E0")
        style.configure("TNotebook.Tab", background="#E8D5A8", foreground="#3E2F1C")
        style.map("TNotebook.Tab", background=[("selected", "#FFFDF7")])

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        header = ttk.Frame(self, padding=(12, 8, 12, 4))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(
            header,
            text="SOLUMA SE - Special Edition for Lily and Bob",
            font=("Segoe UI", 18, "bold"),
            foreground="#7A3B2E",
        ).pack(side="left")
        ttk.Label(header, text="Living Edge AI - local, private, human-decided").pack(
            side="left", padx=(12, 0), pady=(6, 0)
        )
        ttk.Label(header, text=f"v{APP_VERSION} SE").pack(side="right", pady=(6, 0))

        settings = ttk.LabelFrame(self, text="Settings", padding=7)
        settings.grid(row=1, column=0, sticky="ew", padx=12, pady=5)
        settings.columnconfigure(0, weight=1)
        settings.columnconfigure(1, weight=1)
        left = ttk.Frame(settings)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = ttk.Frame(settings)
        right.grid(row=0, column=1, sticky="nsew")
        for frame in (left, right):
            frame.columnconfigure(1, weight=1)
            frame.columnconfigure(3, weight=1)

        self.base_var = tk.StringVar()
        self.model_var = tk.StringVar()
        self.runtime_var = tk.StringVar()
        self.model_file_var = tk.StringVar()
        self.timeout_var = tk.StringVar()
        self.tokens_var = tk.StringVar()
        self.temperature_var = tk.StringVar()
        self.top_p_var = tk.StringVar()
        self.repeat_var = tk.StringVar()
        self.threads_var = tk.StringVar()
        self.context_var = tk.StringVar()
        self.gpu_var = tk.StringVar()
        self.memory_var = tk.BooleanVar()
        self.auto_memory_var = tk.BooleanVar()
        self.db_var = tk.StringVar()
        self.sensor_var = tk.BooleanVar()
        self.tts_var = tk.BooleanVar()
        self.tts_engine_var = tk.StringVar()
        self.tts_voice_var = tk.StringVar()
        self.tts_rate_var = tk.StringVar()
        self.piper_exe_var = tk.StringVar()
        self.piper_model_var = tk.StringVar()

        ttk.Label(left, text="Server URL").grid(row=0, column=0, sticky="w")
        ttk.Entry(left, textvariable=self.base_var).grid(row=0, column=1, columnspan=4, sticky="ew")
        ttk.Label(left, text="Model ID").grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(left, textvariable=self.model_var).grid(row=1, column=1, columnspan=4, sticky="ew", pady=(4, 0))
        ttk.Label(left, text="Runtime").grid(row=2, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(left, textvariable=self.runtime_var).grid(row=2, column=1, columnspan=3, sticky="ew", padx=(4, 0), pady=(4, 0))
        ttk.Button(left, text="Browse...", command=self._browse_runtime).grid(row=2, column=4, sticky="w", padx=(4, 0), pady=(4, 0))
        ttk.Label(left, text="GGUF model").grid(row=3, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(left, textvariable=self.model_file_var).grid(row=3, column=1, columnspan=3, sticky="ew", padx=(4, 0), pady=(4, 0))
        ttk.Button(left, text="Browse...", command=self._browse_model_file).grid(row=3, column=4, sticky="w", padx=(4, 0), pady=(4, 0))
        self.start_button = ttk.Button(left, text="Start llama-server", command=self._start_server)
        self.start_button.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.stop_button = ttk.Button(left, text="Stop llama-server", command=self._stop_server)
        self.stop_button.grid(row=4, column=2, columnspan=2, sticky="ew", padx=(4, 0), pady=(8, 0))
        self.stop_button.configure(state="disabled")
        ttk.Button(left, text="Test connection", command=self._test_connection).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        ttk.Button(left, text="Break test (simulation)", command=self._pause_test).grid(row=5, column=2, columnspan=3, sticky="ew", padx=(4, 0), pady=(5, 0))
        ttk.Checkbutton(left, text="Activity detection", variable=self.sensor_var).grid(row=6, column=0, columnspan=5, sticky="w", pady=(8, 0))

        for row, (label_a, var_a, label_b, var_b) in enumerate(
            (
                ("Timeout (s)", self.timeout_var, "Max tokens", self.tokens_var),
                ("Temperature", self.temperature_var, "Top-p", self.top_p_var),
                ("Repeat penalty", self.repeat_var, "Threads", self.threads_var),
                ("Context", self.context_var, "GPU layers", self.gpu_var),
            ),
            start=0,
        ):
            ttk.Label(right, text=label_a).grid(row=row, column=0, sticky="w")
            ttk.Entry(right, textvariable=var_a, width=9).grid(row=row, column=1, sticky="w")
            ttk.Label(right, text=label_b).grid(row=row, column=2, sticky="w", padx=(8, 0))
            ttk.Entry(right, textvariable=var_b, width=9).grid(row=row, column=3, sticky="w")

        ttk.Checkbutton(right, text="Use local memory", variable=self.memory_var).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(right, text="Auto-save chat", variable=self.auto_memory_var).grid(row=4, column=2, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(right, text="DB").grid(row=5, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(right, textvariable=self.db_var).grid(row=5, column=1, columnspan=2, sticky="ew", padx=(4, 0), pady=(4, 0))
        ttk.Button(right, text="Index...", command=self._index_memory).grid(row=5, column=4, sticky="w", padx=(4, 0), pady=(4, 0))
        ttk.Checkbutton(right, text="Speak replies (TTS)", variable=self.tts_var).grid(row=6, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Combobox(right, textvariable=self.tts_engine_var, values=("sapi", "piper"), state="readonly", width=8).grid(row=6, column=2, sticky="w", pady=(6, 0))
        ttk.Label(right, text="SAPI voice").grid(row=7, column=0, sticky="w", pady=(4, 0))
        self.voice_combo = ttk.Combobox(right, textvariable=self.tts_voice_var, width=32)
        self.voice_combo.grid(row=7, column=1, columnspan=2, sticky="ew", padx=(4, 0), pady=(4, 0))
        ttk.Button(right, text="Refresh voices", command=self._refresh_voices).grid(row=7, column=4, sticky="w", padx=(4, 0), pady=(4, 0))
        ttk.Label(right, text="Rate").grid(row=8, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(right, textvariable=self.tts_rate_var, width=9).grid(row=8, column=1, sticky="w", pady=(4, 0))
        ttk.Button(right, text="Speak last reply", command=self._speak_last).grid(row=8, column=2, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Label(right, text="Piper exe").grid(row=9, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(right, textvariable=self.piper_exe_var).grid(row=9, column=1, columnspan=2, sticky="ew", padx=(4, 0), pady=(4, 0))
        ttk.Button(right, text="Browse...", command=self._browse_piper_exe).grid(row=9, column=4, sticky="w", padx=(4, 0), pady=(4, 0))
        ttk.Label(right, text="Piper voice").grid(row=10, column=0, sticky="w", pady=(4, 0))
        ttk.Entry(right, textvariable=self.piper_model_var).grid(row=10, column=1, columnspan=2, sticky="ew", padx=(4, 0), pady=(4, 0))
        ttk.Button(right, text="Browse...", command=self._browse_piper_model).grid(row=10, column=4, sticky="w", padx=(4, 0), pady=(4, 0))
        ttk.Button(right, text="Save chat", command=self._save_chat).grid(row=11, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Button(right, text="Import chat...", command=self._import_chat).grid(row=11, column=2, columnspan=3, sticky="ew", padx=(4, 0), pady=(8, 0))

        notebook = ttk.Notebook(self)
        notebook.grid(row=2, column=0, sticky="nsew", padx=12, pady=6)
        chat_tab = ttk.Frame(notebook, padding=6)
        character_tab = ttk.Frame(notebook, padding=6)
        notebook.add(chat_tab, text="Chat")
        notebook.add(character_tab, text="Character card")
        chat_tab.columnconfigure(0, weight=1)
        chat_tab.rowconfigure(1, weight=1)

        self.landscape = tk.Canvas(
            chat_tab, height=86, bg="#EAF1E3", highlightthickness=0
        )
        self.landscape.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.landscape.bind("<Configure>", self._draw_landscape)

        self.transcript = scrolledtext.ScrolledText(
            chat_tab, wrap="word", height=10, state="disabled",
            font=("Segoe UI", 10), bg="#FFFDF7", fg="#3E2F1C"
        )
        self.transcript.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.transcript.tag_configure("user", foreground="#1d4ed8")
        self.transcript.tag_configure("assistant", foreground="#111827")
        self.transcript.tag_configure("system", foreground="#6b7280", font=("Segoe UI", 9, "italic"))
        self.transcript.tag_configure("error", foreground="#b91c1c")
        self.input_text = tk.Text(
            chat_tab, height=3, wrap="word", font=("Segoe UI", 10),
            bg="#FFFDF7", fg="#3E2F1C"
        )
        self.input_text.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self.input_text.bind("<Return>", self._on_return)
        self.send_button = ttk.Button(chat_tab, text="Send", command=self._send, width=12)
        self.send_button.grid(row=2, column=1, sticky="ns", padx=(8, 0), pady=(6, 0))
        ttk.Label(chat_tab, text="Enter = Send  |  Shift+Enter = new line", foreground="#8A7A62").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(3, 0)
        )

        self._build_character_tab(character_tab)

        self.pause_frame = ttk.LabelFrame(self, text="Break", padding=7)
        self.pause_frame.columnconfigure(0, weight=1)
        self.pause_label = ttk.Label(self.pause_frame, text="", wraplength=900, justify="left")
        self.pause_label.grid(row=0, column=0, columnspan=3, sticky="w")
        for column, (text, choice) in enumerate(
            (("Yes, 5 min break", 0), ("No, continue", 1), ("Decide later", 2))
        ):
            ttk.Button(
                self.pause_frame, text=text, command=lambda c=choice: self._pause_answer(c)
            ).grid(row=1, column=column, sticky="w", pady=(6, 0), padx=(0, 8))
        self.pause_frame.grid(row=3, column=0, sticky="ew", padx=12, pady=6)
        self.pause_frame.grid_remove()

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status_var, padding=(12, 4, 12, 8)).grid(
            row=4, column=0, sticky="ew"
        )

    def _build_character_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(1, weight=1)
        self.card_name_var = tk.StringVar()
        ttk.Label(parent, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Entry(parent, textvariable=self.card_name_var).grid(row=0, column=1, sticky="ew")
        labels = {
            "description": "Description / persona",
            "scenario": "Scenario",
            "first_mes": "First message",
            "mes_example": "Example dialogue",
            "content": "Content",
        }
        heights = {"description": 3, "scenario": 2, "first_mes": 3, "mes_example": 4, "content": 5}
        self.card_texts: dict[str, tk.Text] = {}
        for row, key in enumerate(CARD_FIELDS, start=1):
            ttk.Label(parent, text=labels[key]).grid(row=row, column=0, sticky="nw", pady=(4, 0))
            widget = tk.Text(
                parent, height=heights[key], wrap="word", font=("Segoe UI", 10),
                bg="#FFFDF7", fg="#3E2F1C"
            )
            widget.grid(row=row, column=1, sticky="nsew", pady=(4, 0))
            self.card_texts[key] = widget
        buttons = ttk.Frame(parent)
        buttons.grid(row=len(CARD_FIELDS) + 1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(buttons, text="Load card...", command=self._load_card).pack(side="left")
        ttk.Button(buttons, text="Save card...", command=self._save_card).pack(side="left", padx=(6, 0))
        ttk.Button(buttons, text="Apply to chat", command=self._apply_character).pack(side="left", padx=(6, 0))
        ttk.Button(buttons, text="Clear", command=self._clear_character).pack(side="left", padx=(6, 0))

    def _draw_landscape(self, _event=None) -> None:
        """Small, soft rural scene above the chat - contrast stays low on purpose."""
        canvas = self.landscape
        canvas.delete("all")
        width = canvas.winfo_width() or 900
        height = canvas.winfo_height() or 86

        canvas.create_rectangle(0, 0, width, height, fill="#EAF1E3", outline="")
        canvas.create_oval(width * 0.83, 10, width * 0.83 + 24, 34, fill="#F3DCA6", outline="")
        canvas.create_polygon(
            0, height,
            0, height * 0.62,
            width * 0.25, height * 0.44,
            width * 0.52, height * 0.66,
            width * 0.78, height * 0.50,
            width, height * 0.64,
            width, height,
            fill="#C2D0AC", outline="",
        )
        canvas.create_polygon(
            0, height,
            0, height * 0.82,
            width * 0.35, height * 0.68,
            width * 0.70, height * 0.83,
            width, height * 0.72,
            width, height,
            fill="#AFC396", outline="",
        )
        barn_x, barn_y = int(width * 0.12), int(height * 0.52)
        canvas.create_rectangle(
            barn_x, barn_y, barn_x + 62, barn_y + 28,
            fill="#B96A5A", outline="#8B3A3A", width=1,
        )
        canvas.create_polygon(
            barn_x - 4, barn_y,
            barn_x + 31, barn_y - 18,
            barn_x + 66, barn_y,
            fill="#8B3A3A", outline="",
        )
        canvas.create_rectangle(
            barn_x + 25, barn_y + 13, barn_x + 37, barn_y + 28,
            fill="#F1E2C2", outline="",
        )
        for x in range(0, width, 74):
            canvas.create_line(x, height * 0.84, x, height * 0.96, fill="#C9B48A", width=2)
        canvas.create_line(0, height * 0.87, width, height * 0.87, fill="#C9B48A", width=2)

    # ---------- settings ----------
    def _apply_settings(self) -> None:
        for key in (
            "base_url", "model", "runtime", "model_file", "timeout", "max_tokens",
            "temperature", "top_p", "repeat_penalty", "threads", "context",
            "gpu_layers", "db", "tts_engine", "tts_voice", "tts_rate", "piper_exe", "piper_model",
        ):
            value = self.settings.get(key, DEFAULTS[key])
            var = self._var_for(key)
            var.set(str(value))
        self.memory_var.set(bool(self.settings.get("memory", DEFAULTS["memory"])))
        self.auto_memory_var.set(bool(self.settings.get("auto_memory", DEFAULTS["auto_memory"])))
        self.sensor_var.set(bool(self.settings.get("sensor", DEFAULTS["sensor"])))
        self.tts_var.set(bool(self.settings.get("tts", DEFAULTS["tts"])))
        self._refresh_voices()
        path = self.settings.get("character_path", "")
        if path and Path(path).is_file():
            self._card_to_ui(load_card(path))

    def _var_for(self, key: str) -> tk.StringVar:
        return {
            "base_url": self.base_var, "model": self.model_var, "runtime": self.runtime_var,
            "model_file": self.model_file_var, "timeout": self.timeout_var,
            "max_tokens": self.tokens_var, "temperature": self.temperature_var,
            "top_p": self.top_p_var, "repeat_penalty": self.repeat_var,
            "threads": self.threads_var, "context": self.context_var,
            "gpu_layers": self.gpu_var, "db": self.db_var, "tts_engine": self.tts_engine_var,
            "tts_voice": self.tts_voice_var, "tts_rate": self.tts_rate_var, "piper_exe": self.piper_exe_var,
            "piper_model": self.piper_model_var,
        }[key]

    def _refresh_voices(self) -> None:
        voices = list_sapi_voices()
        self.voice_combo.configure(values=["(default)", *voices])
        saved = self.tts_voice_var.get().strip()
        if saved and saved != "(default)":
            return  # keep saved or manually typed voice
        self.tts_voice_var.set(preferred_voice(voices) or "(default)")

    def _load_settings(self) -> dict:
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_settings(self) -> None:
        data = {key: self._var_for(key).get().strip() for key in DEFAULTS if key not in (
            "auto_memory", "memory", "sensor", "tts", "window_width", "window_height", "character_path"
        )}
        for key, var in (
            ("auto_memory", self.auto_memory_var), ("memory", self.memory_var),
            ("sensor", self.sensor_var), ("tts", self.tts_var),
        ):
            data[key] = bool(var.get())
        data["character_path"] = self.settings.get("character_path", "")
        geometry = self.geometry()
        match = re.match(r"(\d+)x(\d+)", geometry)
        if match:
            data["window_width"] = int(match.group(1))
            data["window_height"] = int(match.group(2))
        try:
            SETTINGS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    def _number(value: str, fallback: float) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return fallback

    def _browse_runtime(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Select llama-server executable", filetypes=[("Executable", "*.exe"), ("All files", "*.*")])
        if path:
            self.runtime_var.set(path)

    def _browse_model_file(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Select GGUF model", filetypes=[("GGUF model", "*.gguf"), ("All files", "*.*")])
        if path:
            self.model_file_var.set(path)

    def _browse_piper_exe(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Select piper executable", filetypes=[("Executable", "*.exe"), ("All files", "*.*")])
        if path:
            self.piper_exe_var.set(path)

    def _browse_piper_model(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Select Piper voice model", filetypes=[("ONNX model", "*.onnx"), ("All files", "*.*")])
        if path:
            self.piper_model_var.set(path)

    # ---------- card ----------
    def _card_to_ui(self, card: CharacterCard) -> None:
        self.character = card
        self.card_name_var.set(card.name)
        for key in CARD_FIELDS:
            widget = self.card_texts[key]
            widget.delete("1.0", "end")
            widget.insert("1.0", getattr(card, key))

    def _ui_to_card(self) -> CharacterCard:
        card = CharacterCard(name=self.card_name_var.get().strip())
        for key in CARD_FIELDS:
            setattr(card, key, self.card_texts[key].get("1.0", "end").strip())
        if self.character:
            card.extra = dict(self.character.extra)
        return card

    def _load_card(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Load Kobold JSON card", filetypes=[("JSON card", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            card = load_card(path)
        except Exception as exc:
            self._log("error", f"Could not load card: {exc}")
            return
        self._card_to_ui(card)
        self.settings["character_path"] = path
        self._set_status(f"Character loaded: {card.name or Path(path).stem}")

    def _save_card(self) -> None:
        path = filedialog.asksaveasfilename(parent=self, title="Save Kobold JSON card", defaultextension=".json", filetypes=[("JSON card", "*.json")])
        if not path:
            return
        card = self._ui_to_card()
        try:
            save_card(card, path)
        except Exception as exc:
            self._log("error", f"Could not save card: {exc}")
            return
        self.character = card
        self.settings["character_path"] = path
        self._set_status(f"Card saved: {path}")

    def _apply_character(self) -> None:
        self.character = self._ui_to_card()
        self.history = list(self.character.history())
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.configure(state="disabled")
        self._log("system", f"Character applied: {self.character.name or '(unnamed)'}")
        for turn in self.history:
            self._log(turn["role"], turn["content"])
        self.bridge = None  # next request rebuilds the system prompt

    def _clear_character(self) -> None:
        self.character = None
        self.card_name_var.set("")
        for widget in self.card_texts.values():
            widget.delete("1.0", "end")
        self._log("system", "Character cleared.")

    # ---------- transcript ----------
    def _log(self, role: str, text: str) -> None:
        self.transcript.configure(state="normal")
        prefix = {"user": "You: ", "assistant": "SOLUMA: ", "system": "", "error": "Error: "}[role]
        self.transcript.insert("end", prefix + text.strip() + "\n\n", role)
        self.transcript.configure(state="disabled")
        self.transcript.see("end")

    def _clear_chat(self) -> None:
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.configure(state="disabled")
        self.history = []

    def _set_status(self, text: str) -> None:
        self.status_var.set(text)

    def _on_return(self, event) -> str | None:
        if event.state & 0x1:
            return None
        self._send()
        return "break"

    # ---------- background work ----------
    def _spawn(self, work) -> None:
        self.busy = True
        self.send_button.configure(state="disabled")

        def run() -> None:
            try:
                work()
            except Exception as exc:
                self.queue.put(("error", f"{type(exc).__name__}: {exc}"))
            finally:
                self.queue.put(("busy", False))

        threading.Thread(target=run, daemon=True).start()

    def _poll_queue(self) -> None:
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "assistant":
                self.last_answer = payload
                self._log("assistant", payload)
            elif kind == "system":
                self._log("system", payload)
            elif kind == "error":
                self._log("error", payload)
            elif kind == "status":
                self._set_status(payload)
            elif kind == "server":
                self.start_button.configure(state="disabled" if payload else "normal")
                self.stop_button.configure(state="normal" if payload else "disabled")
            elif kind == "speak":
                threading.Thread(target=self._speak_worker, args=(payload,), daemon=True).start()
            elif kind == "busy":
                self.busy = bool(payload)
                self.send_button.configure(state="normal" if not self.busy else "disabled")
        self.after(200, self._poll_queue)

    def _send(self) -> None:
        task = self.input_text.get("1.0", "end").strip()
        if not task or self.busy:
            return
        self.input_text.delete("1.0", "end")
        self._log("user", task)
        self.history.append({"role": "user", "content": task})
        self._spawn(lambda: self._chat_worker(task))

    def _chat_worker(self, task: str) -> None:
        if self.bridge is None:
            self.bridge, self.model = discover(
                self.base_var.get().strip(),
                self._number(self.timeout_var.get(), 600),
                self.model_var.get().strip() or None,
            )
            self.queue.put(("status", f"Connected: {self.model} @ {self.bridge.base}"))
        memory = ""
        if self.memory_var.get():
            try:
                memory = retrieve(task, Path(self.db_var.get().strip()))
            except Exception as exc:
                self.queue.put(("system", f"Memory unavailable: {exc}"))
        answer = self.bridge.chat(
            self.model,
            task,
            memory,
            int(self._number(self.tokens_var.get(), 8192)),
            history=self.history[:-1],
            character=self.character,
            temperature=self._number(self.temperature_var.get(), 0.2),
            top_p=self._number(self.top_p_var.get(), 0.9),
            repeat_penalty=self._number(self.repeat_var.get(), 1.1),
        )
        self.history.append({"role": "assistant", "content": answer})
        self.history = self.history[-40:]
        if self.auto_memory_var.get():
            try:
                saved = append_chat(Path(self.db_var.get().strip()), self.history[-2:], "soluma-gui")
                if saved:
                    self.queue.put(("status", f"Chat auto-saved ({saved} exchanges)"))
            except Exception as exc:
                self.queue.put(("system", f"Auto-save failed: {exc}"))
        if self.tts_var.get():
            self.queue.put(("speak", answer))
        self.queue.put(("assistant", answer))

    def _test_connection(self) -> None:
        def work() -> None:
            bridge, model = discover(
                self.base_var.get().strip(),
                self._number(self.timeout_var.get(), 600),
                self.model_var.get().strip() or None,
            )
            answer = self_test(bridge, model)
            self.bridge, self.model = bridge, model
            if self_test_passed(answer):
                self.queue.put(("status", f"Self-test passed: {model} @ {bridge.base}"))
                self.queue.put(("system", f"Self-test passed ({answer!r}). Model identity is not proven."))
            else:
                self.queue.put(("status", f"Connected: {model} @ {bridge.base} (word mismatch)"))
                self.queue.put(("system", f"Connected, but the self-test answer was {answer!r}. Chat still works."))

        self._spawn(work)

    def _start_server(self) -> None:
        if self.busy or self.server.running:
            return

        def work() -> None:
            base = self.base_var.get().strip()
            state = self.server.start(
                self.runtime_var.get().strip(),
                self.model_file_var.get().strip(),
                base_url=base,
                port=urlsplit(base).port or 8080,
                threads=int(self._number(self.threads_var.get(), 6)),
                context=int(self._number(self.context_var.get(), 4096)),
                gpu_layers=int(self._number(self.gpu_var.get(), 0)),
                timeout=self._number(self.timeout_var.get(), 600),
                on_status=lambda text: self.queue.put(("status", text)),
            )
            self.queue.put(("server", True))
            self.queue.put(("status", f"llama-server {state}"))
            self.queue.put(("system", f"llama-server {state}. Output: {self.server.log_path}"))

        self._spawn(work)

    def _stop_server(self) -> None:
        self.server.stop()
        self.bridge = None
        self.queue.put(("server", False))
        self.queue.put(("status", "llama-server stopped"))
        self.queue.put(("system", "llama-server stopped. It will also stop when you close SOLUMA."))

    # ---------- memory ----------
    def _index_memory(self) -> None:
        source = filedialog.askdirectory(parent=self, initialdir=str(ROOT), title="Select folder with text files")
        if not source:
            return

        def work() -> None:
            count = ingest(source, Path(self.db_var.get().strip()), replace=False)
            self.queue.put(("status", f"Indexed {count} chunks"))
            self.queue.put(("system", f"Indexed {count} chunks from {source} locally."))

        self._spawn(work)

    def _save_chat(self) -> None:
        if not self.history:
            self._set_status("Nothing to save yet")
            return

        def work() -> None:
            count = append_chat(Path(self.db_var.get().strip()), self.history, "soluma-gui")
            self.queue.put(("status", f"Saved {count} chat exchanges"))
            self.queue.put(("system", f"Saved {count} exchanges to long-term memory."))

        self._spawn(work)

    def _import_chat(self) -> None:
        paths = filedialog.askopenfilenames(
            parent=self,
            title="Select chat transcripts (JSON / JSONL / MD / TXT)",
            filetypes=[("Chat files", "*.json *.jsonl *.md *.txt"), ("All files", "*.*")],
        )
        if not paths:
            return

        def work() -> None:
            count = import_chat_files(paths, Path(self.db_var.get().strip()))
            self.queue.put(("status", f"Imported {count} chat exchanges"))
            self.queue.put(("system", f"Imported {count} exchanges from {len(paths)} file(s)."))

        self._spawn(work)

    # ---------- speech ----------
    def _speak_worker(self, text: str) -> None:
        try:
            speak(
                text,
                self.tts_engine_var.get(),
                int(self._number(self.tts_rate_var.get(), 180)),
                self.piper_exe_var.get().strip(),
                self.piper_model_var.get().strip(),
                self.tts_voice_var.get().strip(),
            )
        except Exception as exc:
            self.queue.put(("error", f"Speech failed: {exc}"))

    def _speak_last(self) -> None:
        if not self.last_answer:
            self._set_status("No reply to speak yet")
            return
        threading.Thread(target=self._speak_worker, args=(self.last_answer,), daemon=True).start()

    # ---------- break ----------
    def _pause_test(self) -> None:
        self._log("system", "Break test (simulation): this is the question you would see. You decide.")
        self._show_pause("suggest_pause", 55)

    def _show_pause(self, hint: str, minutes: float) -> None:
        message = pause_message(hint, minutes)
        if not message:
            return
        self.pause_label.configure(text=message)
        self._active_pause = hint
        self.pause_frame.grid()

    def _pause_answer(self, choice: int) -> None:
        hint = self._active_pause or "suggest_pause"
        if self.monitor:
            if choice == 0:
                self.monitor.reset()
                self.monitor.snooze(5)
            elif choice == 1:
                self.monitor.snooze(10)
            else:
                self.monitor.snooze(5)
        answers = (
            "Okay, 5 minutes of break. I'm here.",
            "All right, I'll stay out of your way.",
            "Later is an answer too. I won't ask again.",
        )
        self._log("system", answers[choice])
        self._prompted_hint = hint
        self._active_pause = None
        self.pause_frame.grid_remove()

    def _ui_tick(self) -> None:
        self._sensor_counter += 1
        if self._sensor_counter >= 5 and self.sensor_var.get():
            self._sensor_counter = 0
            if self.monitor is None:
                self.monitor = ActivityMonitor(STATE_PATH)
                if self.monitor.activity_source.startswith("timer-fallback"):
                    self._log("system", "pynput unavailable - activity is a labelled timer simulation.")
            context = self.monitor.tick()
            hint = context["pause_hint"]
            minutes = context["deep_work_minutes"]
            server = "running" if self.server.running else "stopped"
            self._set_status(
                f"Server: {server} | Activity: {context['activity_source']} | "
                f"Deep work {minutes:.0f} min | Break: {hint}"
            )
            if hint != "none" and hint != self._prompted_hint:
                self._show_pause(hint, minutes)
                self._prompted_hint = hint
            elif hint == "none":
                self._prompted_hint = "none"
        self.after(1000, self._ui_tick)

    def _on_close(self) -> None:
        self.server.stop()
        if self.monitor:
            self.monitor.stop()
        self._save_settings()
        self.destroy()


def main() -> None:
    SolumaApp().mainloop()


if __name__ == "__main__":
    main()
