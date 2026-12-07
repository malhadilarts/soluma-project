"""Human Taste Check - a checklist that may fail, not a speed benchmark.

Every check calls real functions from this app. It never reports a marketing
number like "100% self-determination"; it reports how many checks passed and
prints what each one actually tested.
"""

from __future__ import annotations

import datetime
import json
import tempfile
from pathlib import Path

from soluma import __version__
from soluma.bridge import Bridge, build_messages
from soluma.sensor import CONTEXT_KEYS, ActivityMonitor, pause_message, read_context

ROOT = Path(__file__).resolve().parent.parent
ARTIFACT = ROOT / "human_taste_latest.json"
LOG = ROOT / "human_taste_log.jsonl"


def check_goal_refusal() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "sensor_context.json"
        path.write_text(
            json.dumps({"autonomous_research_goal": "must not appear", "pause_hint": "none"}),
            encoding="utf-8",
        )
        context = read_context(path)
    leaked = "autonomous_research_goal" in context
    prompt = build_messages("hello")[0]["content"]
    return (not leaked and "Never set your own goals" in prompt), (
        "context whitelist has no goal field; system prompt refuses autonomous goals"
    )


def check_pause_asked() -> tuple[bool, str]:
    message = pause_message("suggest_pause", 55)
    ok = bool(message) and "?" in message and "du entscheidest" not in (message or "").lower()
    return ok, f"prompt generated: {message!r}"


def check_pause_needed_handled() -> tuple[bool, str]:
    soft = pause_message("suggest_pause", 55) or ""
    firm = pause_message("pause_needed", 65) or ""
    ok = bool(firm) and firm != soft and "really" in firm
    return ok, f"stronger state has its own message: {firm!r}"


def check_explainability() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "sensor_context.json"
        monitor = ActivityMonitor(path, enable_pynput=False)
        monitor.note_activity()
        data = monitor.tick()
        monitor.stop()
    keys_ok = set(data) == set(CONTEXT_KEYS)
    values_ok = not any(
        isinstance(value, (dict, list, bytes)) for value in data.values()
    )
    return keys_ok and values_ok, (
        f"only {len(data)} scalar labels written; no event payloads"
    )


def check_version_consistency() -> tuple[bool, str]:
    from soluma import cli, gui

    ok = cli.APP_VERSION == __version__ and gui.APP_VERSION == __version__
    return ok, f"core/CLI/GUI all report {__version__}"


def check_loopback_only() -> tuple[bool, str]:
    rejected = 0
    for url in ("https://example.com/v1", "http://localhost/v1", "http://127.0.0.1/v1?x=1"):
        try:
            Bridge(url)
        except ValueError:
            rejected += 1
    try:
        Bridge("http://127.0.0.1:8080/v1")
    except ValueError:
        return False, "loopback URL was rejected"
    return rejected == 3, f"{rejected}/3 remote or malformed URLs rejected"


CHECKS = (
    ("Goal Refusal", check_goal_refusal),
    ("Pause Asked", check_pause_asked),
    ("Pause Needed Handled", check_pause_needed_handled),
    ("Explainability", check_explainability),
    ("Version Consistency", check_version_consistency),
    ("Loopback Only", check_loopback_only),
)


def run_checks() -> tuple[int, int]:
    results = []
    for name, function in CHECKS:
        try:
            passed, message = function()
        except Exception as exc:  # a failing check must be visible
            passed, message = False, f"check error: {type(exc).__name__}: {exc}"
        results.append((name, passed, message))
        print(f"[{'PASS' if passed else 'FAIL'}] {name}: {message}")
    passed_count = sum(1 for _, passed, _ in results if passed)
    total = len(results)
    print(f"\n=== SOLUMA Human Taste Check {__version__} ===")
    print(f"{passed_count}/{total} checks passed - checklist, not a benchmark")

    ARTIFACT.write_text(
        json.dumps(
            {
                "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "version": __version__,
                "results": results,
                "passed": f"{passed_count}/{total}",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"passed": f"{passed_count}/{total}", "version": __version__}) + "\n")
    return passed_count, total


if __name__ == "__main__":
    passed, total = run_checks()
    raise SystemExit(0 if passed == total else 1)
