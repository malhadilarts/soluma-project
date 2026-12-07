"""Optional offline text-to-speech.

SAPI uses the voice already installed on Windows - no download, no cloud.
Piper is optional and needs a locally downloaded voice model; both stay offline.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


def parse_voice_list(output: str) -> list[str]:
    """Parse `Name|Culture|Gender` lines from the PowerShell SAPI query."""
    voices = []
    for line in output.splitlines():
        parts = [part.strip() for part in line.strip().split("|")]
        if len(parts) >= 2 and parts[0]:
            voices.append(f"{parts[0]} ({parts[1]})")
    return voices


def preferred_voice(voices: list[str]) -> str:
    """Pick an English voice first - the UI is English by request."""
    for voice in voices:
        low = voice.lower()
        if "en-" in low or "english" in low:
            return voice
    return voices[0] if voices else ""


def list_sapi_voices() -> list[str]:
    """Return the locally installed SAPI voices, e.g. 'Aria (en-US)'."""
    if sys.platform != "win32":
        return []
    command = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.GetInstalledVoices() | ForEach-Object { "
        "$v = $_.VoiceInfo; Write-Output (\"{0}|{1}|{2}\" -f $v.Name, $v.Culture, $v.Gender) "
        "}; $s.Dispose()"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
            check=True,
            timeout=30,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_voice_list(result.stdout)


def speak(
    text: str,
    engine: str = "sapi",
    rate: int = 180,
    piper_exe: str = "",
    piper_model: str = "",
    voice: str = "",
) -> None:
    """Speak text. Raises a clear error if the chosen engine is unavailable."""
    text = text.strip()
    if not text:
        return
    if engine == "piper":
        _speak_piper(text, piper_exe, piper_model)
    else:
        _speak_sapi(text, rate, voice)


def _speak_sapi(text: str, rate: int, voice: str = "") -> None:
    if sys.platform != "win32":
        raise RuntimeError("Windows SAPI is only available on Windows")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "speech.txt"
        source.write_text(text, encoding="utf-8")
        sapi_rate = max(-10, min(10, int(round((rate - 180) / 20))))
        select = ""
        if voice:
            voice_name = voice.split(" (")[0].replace("'", "''")
            select = f"$s.SelectVoice('{voice_name}'); "
        command = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {sapi_rate}; "
            + select
            + f"$s.Speak((Get-Content -Raw -LiteralPath '{source}' -Encoding UTF8)); "
            "$s.Dispose()"
        )
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                check=True,
                timeout=120,
                capture_output=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError(f"SAPI speech failed (voice {voice or 'default'}?): {exc}") from exc


def _speak_piper(text: str, executable: str, model: str) -> None:
    if sys.platform != "win32":
        raise RuntimeError("Piper playback currently needs Windows")
    exe, voice = Path(executable), Path(model)
    if not exe.is_file() or not voice.is_file():
        raise ValueError("Set a valid Piper executable and voice model first")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "speech.wav"
        try:
            subprocess.run(
                [str(exe), "--model", str(voice), "--output_file", str(wav)],
                input=text,
                text=True,
                check=True,
                timeout=120,
                capture_output=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError(f"Piper synthesis failed: {exc}") from exc
        import winsound

        winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
