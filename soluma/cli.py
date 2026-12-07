"""Headless entry point: chat, self-test, server, memory and the pause flow."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from soluma import __version__
from soluma.bridge import discover, self_test, self_test_passed
from soluma.character import load as load_card
from soluma.defaults import DEFAULTS, ROOT
from soluma.memory import import_chat_files, ingest, retrieve
from soluma.sensor import pause_message, read_context, run_daemon
from soluma.server import ServerManager
from soluma.speech import speak

APP_VERSION = __version__


def maybe_ask_pause(state_path: Path) -> None:
    """Ask on the terminal and actually read the human's answer."""
    context = read_context(state_path)
    message = pause_message(
        context.get("pause_hint", "none"), context.get("deep_work_minutes", 0)
    )
    if not message:
        return
    print(f"\nSOLUMA: {message}")
    try:
        answer = input(
            "[y] Yes, 5 min break | [n] No, continue | [Enter] Decide later> "
        ).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if answer in ("y", "j"):
        print("Okay, 5 minutes of break. I'm here.")
    elif answer == "n":
        print("All right, I'll stay out of your way.")
    else:
        print("Later is an answer too. I won't ask again.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"SOLUMA {APP_VERSION} - 100% local")
    parser.add_argument("--version", action="version", version=APP_VERSION)
    parser.add_argument("--task", help="question / task for the local model")
    parser.add_argument("--self-test", action="store_true", help="ask the model for one word")
    parser.add_argument("--checks", action="store_true", help="run the Human Taste Check")
    parser.add_argument("--start-sensor", action="store_true", help="run the activity monitor")
    parser.add_argument("--start-server", action="store_true", help="start local llama-server and wait")
    parser.add_argument("--server-exe", default=os.environ.get("SOLUMA_SERVER", ""))
    parser.add_argument("--model-file", default=os.environ.get("SOLUMA_MODEL", ""))
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--timeout", type=float, default=DEFAULTS["timeout"])
    parser.add_argument("--max-tokens", type=int, default=DEFAULTS["max_tokens"])
    parser.add_argument("--temperature", type=float, default=DEFAULTS["temperature"])
    parser.add_argument("--top-p", type=float, default=DEFAULTS["top_p"])
    parser.add_argument("--repeat-penalty", type=float, default=DEFAULTS["repeat_penalty"])
    parser.add_argument("--threads", type=int, default=DEFAULTS["threads"])
    parser.add_argument("--context", type=int, default=DEFAULTS["context"])
    parser.add_argument("--gpu-layers", type=int, default=DEFAULTS["gpu_layers"])
    parser.add_argument("--memory", action="store_true")
    parser.add_argument("--memory-only", action="store_true")
    parser.add_argument("--ingest", metavar="DIR", help="index text files into --db")
    parser.add_argument("--import-chat", nargs="+", metavar="FILE", help="import chat transcripts")
    parser.add_argument("--replace", action="store_true", help="allow overwriting the memory table")
    parser.add_argument("--db", type=Path, default=Path(DEFAULTS["db"]))
    parser.add_argument("--character", metavar="JSON", help="load a Kobold character card")
    parser.add_argument("--tts", action="store_true", help="speak the answer")
    parser.add_argument("--tts-engine", choices=("sapi", "piper"), default="sapi")
    parser.add_argument("--tts-voice", default="", help="SAPI voice name (e.g. 'Aria (en-US)')")
    parser.add_argument("--piper-exe", default="")
    parser.add_argument("--piper-model", default="")
    parser.add_argument("--no-pause-check", action="store_true")
    args = parser.parse_args(argv)

    if args.start_sensor:
        run_daemon(ROOT / "sensor_context.json")
        return 0
    if args.start_server:
        manager = ServerManager(ROOT)
        try:
            state = manager.start(
                args.server_exe,
                args.model_file,
                base_url=args.base_url or DEFAULTS["base_url"],
                port=8080,
                threads=args.threads,
                context=args.context,
                gpu_layers=args.gpu_layers,
                timeout=args.timeout,
                on_status=print,
            )
            print(f"llama-server {state}. Ctrl+C to stop.")
            while manager.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print()
        except Exception as exc:
            print(f"SOLUMA ERROR: {exc}", file=sys.stderr)
            return 1
        finally:
            manager.stop()
        return 0
    if args.checks:
        from soluma.checks import run_checks

        passed, total = run_checks()
        return 0 if passed == total else 1
    if args.ingest:
        try:
            count = ingest(args.ingest, args.db, args.replace)
        except Exception as exc:
            print(f"SOLUMA ERROR: {exc}", file=sys.stderr)
            return 1
        print(f"Indexed {count} chunks into {args.db}")
        return 0
    if args.import_chat:
        try:
            count = import_chat_files(args.import_chat, args.db)
        except Exception as exc:
            print(f"SOLUMA ERROR: {exc}", file=sys.stderr)
            return 1
        print(f"Imported {count} chat exchanges into {args.db}")
        return 0
    if not args.task and not args.self_test:
        parser.error("specify --task, --self-test, --checks, --ingest, --import-chat, --start-sensor or --start-server")
    if not 0 < args.timeout <= 3600 or not 1 <= args.max_tokens <= 8192:
        parser.error("invalid timeout or max-tokens")
    if args.self_test and (args.task or args.memory or args.memory_only):
        parser.error("--self-test runs alone")

    if not args.no_pause_check:
        maybe_ask_pause(ROOT / "sensor_context.json")

    try:
        card = load_card(args.character) if args.character else None
        memory = ""
        if args.memory or args.memory_only:
            memory = retrieve(args.task, args.db)
        if args.memory_only:
            print(memory or "No memory matches")
            return 0

        bridge, model = discover(args.base_url, args.timeout, args.model)
        print(f"Endpoint: {bridge.base}; model: {model}")
        answer = (
            self_test(bridge, model)
            if args.self_test
            else bridge.chat(
                model,
                args.task,
                memory,
                args.max_tokens,
                history=card.history() if card else None,
                character=card,
                temperature=args.temperature,
                top_p=args.top_p,
                repeat_penalty=args.repeat_penalty,
            )
        )
        print(answer)
        if args.self_test:
            if self_test_passed(answer):
                print("PASS: local endpoint returned the expected word (not proof of model identity).")
            else:
                print(
                    f"WARN: local endpoint answered {answer!r} instead of SOLUMA. "
                    "Connectivity is fine; check model/template if you expected an exact match."
                )
        elif args.tts:
            speak(
                answer,
                args.tts_engine,
                DEFAULTS["tts_rate"],
                args.piper_exe,
                args.piper_model,
                args.tts_voice,
            )
        return 0
    except Exception as exc:
        print(f"SOLUMA ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
