"""Start and stop the local llama.cpp server from inside the app.

The process is a child of SOLUMA, listens on loopback only, and its output goes
to a local log file. No cloud, no elevation, no hidden background service.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from soluma.bridge import Bridge

LOG_NAME = "llama_server.log"


class ServerManager:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.log_path = self.root / LOG_NAME
        self.process: subprocess.Popen | None = None

    @staticmethod
    def endpoint_up(base_url: str, timeout: float = 1.0) -> bool:
        try:
            Bridge(base_url, timeout).models()
            return True
        except Exception:
            return False

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(
        self,
        server_exe: str,
        model_file: str,
        base_url: str = "http://127.0.0.1:8080/v1",
        port: int = 8080,
        threads: int = 6,
        context: int = 2048,
        gpu_layers: int = 0,
        timeout: float = 180.0,
        on_status=None,
    ) -> str:
        server = Path(server_exe).expanduser()
        model = Path(model_file).expanduser()
        if not server.is_file():
            raise ValueError(f"llama-server executable not found: {server}")
        if not model.is_file():
            raise ValueError(f"GGUF model not found: {model}")
        if self.running:
            raise RuntimeError("llama-server is already running")
        if self.endpoint_up(base_url):
            return "already running outside SOLUMA"

        args = [
            str(server),
            "-m",
            str(model),
            "-t",
            str(threads),
            "-c",
            str(context),
            "-ngl",
            str(gpu_layers),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ]
        options = {
            "stdout": self.log_path.open("ab"),
            "stderr": subprocess.STDOUT,
            "cwd": str(server.parent),
        }
        if sys.platform == "win32":
            options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            self.process = subprocess.Popen(args, **options)
        finally:
            options["stdout"].close()

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(
                    f"llama-server exited with code {self.process.returncode}. "
                    f"See {self.log_path}"
                )
            if self.endpoint_up(base_url):
                return f"running (PID {self.process.pid})"
            if on_status:
                on_status("Loading local model...")
            time.sleep(0.5)
        self.stop()
        raise TimeoutError(f"Server did not become ready within {timeout:.0f}s. See {self.log_path}")

    def stop(self) -> None:
        if self.process is None:
            return
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self.process = None
