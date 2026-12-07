import json
import tempfile
import unittest
from pathlib import Path

from soluma.character import CharacterCard, load, save


class CharacterTests(unittest.TestCase):
    def test_kobold_aliases_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "card.json"
            path.write_text(
                json.dumps({
                    "char_name": "Aurelia",
                    "char_persona": "A careful companion.",
                    "world_scenario": "A quiet room.",
                    "first_mes": "Hello, I am here.",
                    "mes_example": "{{user}}: Hi\n{{char}}: Hello!",
                    "content": "Remember the garden.",
                    "metadata": {"creator": "Joseph"},
                }),
                encoding="utf-8",
            )
            card = load(path)
            self.assertEqual(card.name, "Aurelia")
            self.assertEqual(card.description, "A careful companion.")
            self.assertEqual(card.scenario, "A quiet room.")
            self.assertEqual(card.first_mes, "Hello, I am here.")
            self.assertEqual(card.content, "Remember the garden.")
            self.assertEqual(card.extra["metadata"]["creator"], "Joseph")
            self.assertIn("You are Aurelia.", card.system_text())

            out = Path(tmp) / "saved.json"
            save(card, out)
            reloaded = load(out)
            self.assertEqual(reloaded.name, "Aurelia")
            self.assertEqual(reloaded.content, "Remember the garden.")
            self.assertEqual(reloaded.extra["metadata"]["creator"], "Joseph")

    def test_history_from_first_message_and_example(self):
        card = CharacterCard(
            name="Aurelia",
            first_mes="Hi there.",
            mes_example="{{user}}: Hello\n{{char}}: Hi!\n{{user}}: Again\n{{char}}: Still here.",
        )
        history = card.history()
        self.assertEqual(history[0], {"role": "assistant", "content": "Hi there."})
        self.assertIn({"role": "user", "content": "Hello"}, history)
        self.assertIn({"role": "assistant", "content": "Hi!"}, history)

    def test_plain_text_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.txt"
            path.write_text("free form character notes", encoding="utf-8")
            card = load(path)
            self.assertEqual(card.content, "free form character notes")


if __name__ == "__main__":
    unittest.main()
