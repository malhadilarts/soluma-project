"""Kobold-style JSON character cards.

Loads the common KoboldAI/SillyTavern key variants, keeps unknown fields on save,
and converts the card into system instructions plus an optional opening history.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

ALIASES = {
    "name": ("name", "char_name", "character_name"),
    "description": ("description", "persona", "char_persona", "personality"),
    "scenario": ("scenario", "world_scenario"),
    "first_mes": ("first_mes", "first_message", "greeting"),
    "mes_example": ("mes_example", "example_dialogue", "examples"),
    "system_prompt": ("system_prompt", "system", "instruction"),
    "content": ("content", "notes", "character_note"),
}


@dataclass
class CharacterCard:
    name: str = ""
    description: str = ""
    scenario: str = ""
    first_mes: str = ""
    mes_example: str = ""
    system_prompt: str = ""
    content: str = ""
    extra: dict = field(default_factory=dict)

    def system_text(self) -> str:
        parts = []
        if self.name:
            parts.append(f"You are {self.name}.")
        if self.description:
            parts.append("Character: " + self.description)
        if self.scenario:
            parts.append("Scenario: " + self.scenario)
        if self.content:
            parts.append("Additional content: " + self.content)
        if self.system_prompt:
            parts.append("Character instructions: " + self.system_prompt)
        return "\n".join(parts)

    def history(self) -> list[dict]:
        """Opening message plus up to 12 parsed example turns."""
        turns: list[dict] = []
        if self.first_mes:
            turns.append({"role": "assistant", "content": self.first_mes})
        for line in self.mes_example.splitlines():
            line = line.strip()
            if not line or line in ("<START>",):
                continue
            match = re.match(r"^(.+?):\s*(.+)$", line)
            if not match:
                continue
            speaker, text = match.groups()
            low = speaker.lower()
            if "user" in low or low in ("you", "human"):
                turns.append({"role": "user", "content": text})
            elif "char" in low or self.name and self.name.lower() in low:
                turns.append({"role": "assistant", "content": text})
            if len(turns) >= 12:
                break
        return turns


def _pick(data: dict, field_name: str) -> tuple[str, bool]:
    for key in ALIASES[field_name]:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip(), True
    return "", False


def load(path: Path | str) -> CharacterCard:
    """Read a JSON card; a plain text file becomes the card's content."""
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        data = json.loads(text)
    except (ValueError, json.JSONDecodeError):
        return CharacterCard(name=path.stem, content=text.strip())

    if isinstance(data, list):
        data = data[0] if data and isinstance(data[0], dict) else {}
    if not isinstance(data, dict):
        data = {}

    card = CharacterCard()
    used: set[str] = set()
    for field_name in ALIASES:
        value, found = _pick(data, field_name)
        setattr(card, field_name, value)
        if found:
            used.update(ALIASES[field_name])
    card.extra = {key: value for key, value in data.items() if key not in used}
    return card


def save(card: CharacterCard, path: Path | str) -> None:
    """Write a JSON card, preserving fields this app does not display."""
    data = {
        "name": card.name,
        "description": card.description,
        "scenario": card.scenario,
        "first_mes": card.first_mes,
        "mes_example": card.mes_example,
        "system_prompt": card.system_prompt,
        "content": card.content,
        "spec": "kobold",
        "spec_version": 1,
    }
    data.update(card.extra)
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
