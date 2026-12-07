"""Activity-aware pause monitor.

Privacy rule: only counters and labels are written to sensor_context.json.
Mouse positions, key names, keystrokes and timestamps of individual events are
never stored. With pynput the activity signal is real; without it the monitor
falls back to a wall-clock timer and says so in ``activity_source``.
"""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

IDLE_RESET_SECONDS = 180
SUGGEST_AFTER_MIN = 50
NEEDED_AFTER_MIN = 60

PAUSE_MESSAGES = {
    "suggest_pause": (
        "You've been in deep work for {minutes:.0f} minutes. "
        "Would you like a short break? I'll stay here, no pressure."
    ),
    "pause_needed": (
        "You've been at this for {minutes:.0f} minutes straight. "
        "I really recommend a break now - you decide."
    ),
}

CONTEXT_KEYS = (
    "timestamp",
    "state",
    "deep_work_minutes",
    "pause_hint",
    "network",
    "motion",
    "focus_score",
    "frustration",
    "activity_source",
)


def pause_message(hint: str, minutes: float) -> str | None:
    """Return the human-facing prompt for a pause hint, or None."""
    template = PAUSE_MESSAGES.get(hint)
    if not template:
        return None
    return template.format(minutes=max(0.0, minutes))


def read_context(path: Path | str) -> dict:
    """Read only known labels; ignore every other field (goal refusal)."""
    result: dict = {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return result
    if not isinstance(data, dict):
        return result
    for key in CONTEXT_KEYS:
        if key in data:
            result[key] = data[key]
    return result


class ActivityMonitor:
    """Tracks activity in seconds and derives a pause hint from it."""

    def __init__(
        self,
        state_path: Path | str = "sensor_context.json",
        enable_pynput: bool = True,
    ):
        self.state_path = Path(state_path)
        self.minutes = 0.0
        self.last_activity = time.monotonic()
        self.last_tick = time.monotonic()
        self.hint = "none"
        self.snoozed_until = 0.0
        self.activity_source = "none"
        self._lock = threading.Lock()
        self._listeners: list = []
        if enable_pynput:
            self._start_listeners()

    def _start_listeners(self) -> None:
        try:
            from pynput import keyboard, mouse

            def on_event(*_args, **_kwargs):
                self.note_activity()

            listeners = [
                mouse.Listener(on_move=on_event, on_click=on_event, on_scroll=on_event),
                keyboard.Listener(on_press=on_event),
            ]
            for listener in listeners:
                listener.daemon = True
                listener.start()
            self._listeners = listeners
            self.activity_source = "pynput"
        except Exception as exc:  # no display, no permission, missing package
            self.activity_source = f"timer-fallback ({type(exc).__name__})"

    def note_activity(self) -> None:
        """Called by input listeners. Only the time of the event is used."""
        with self._lock:
            now = time.monotonic()
            if now - self.last_activity >= IDLE_RESET_SECONDS:
                self.minutes = 0.0
                self.hint = "none"
            self.last_activity = now

    def snooze(self, minutes: float) -> None:
        """Human answered - suppress further prompts for a while."""
        with self._lock:
            self.snoozed_until = time.monotonic() + minutes * 60
            self.hint = "none"

    def reset(self) -> None:
        """Start a fresh work block after an accepted break."""
        with self._lock:
            self.minutes = 0.0
            self.hint = "none"
            self.last_activity = time.monotonic()
            self.snoozed_until = 0.0

    def stop(self) -> None:
        for listener in self._listeners:
            try:
                listener.stop()
            except Exception:
                pass
        self._listeners = []

    def tick(self) -> dict:
        """Advance the clock, update the hint and write the context file."""
        with self._lock:
            now = time.monotonic()
            elapsed = max(0.0, now - self.last_tick)
            self.last_tick = now
            if self.activity_source == "pynput":
                if now - self.last_activity >= IDLE_RESET_SECONDS:
                    self.minutes = 0.0
                else:
                    self.minutes += elapsed / 60
            else:
                # Simulation: wall-clock only, explicitly labelled as such.
                self.minutes += elapsed / 60

            if self.minutes >= NEEDED_AFTER_MIN:
                self.hint = "pause_needed"
            elif self.minutes >= SUGGEST_AFTER_MIN:
                self.hint = "suggest_pause"
            else:
                self.hint = "none"
            if now < self.snoozed_until:
                self.hint = "none"

            data = {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "state": "deep_work" if self.minutes > 2 else "active",
                "deep_work_minutes": round(self.minutes, 1),
                "pause_hint": self.hint,
                "network": "unknown",
                "motion": "still",
                "focus_score": round(max(0.0, 1.0 - self.minutes / 120), 3),
                "frustration": "low",
                "activity_source": self.activity_source,
            }
        tmp = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)
        return data


def run_daemon(state_path: Path | str = "sensor_context.json") -> None:
    """Standalone sensor process (headless alternative to the GUI)."""
    monitor = ActivityMonitor(state_path)
    print("SOLUMA sensor monitor - labels only, no raw input data")
    print(f"Activity source: {monitor.activity_source}")
    print(f"Writing {monitor.state_path} every 5s. Ctrl+C to stop.")
    try:
        while True:
            data = monitor.tick()
            message = pause_message(data["pause_hint"], data["deep_work_minutes"])
            if message:
                print(f"\nSOLUMA: {message}")
            time.sleep(5)
    except KeyboardInterrupt:
        monitor.stop()
        print("\nSensor monitor stopped.")


if __name__ == "__main__":
    run_daemon()
