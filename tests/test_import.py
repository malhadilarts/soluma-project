import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from soluma.memory import append_chat, import_chat_files, parse_chat_text, retrieve

HAS_LANCEDB = importlib.util.find_spec("lancedb") is not None


class ImportTests(unittest.TestCase):
    def test_markdown_export(self):
        text = """# Chat

## 👤 User

Hello there.

## 🤖 Assistant

Hi! How can I help?
"""
        turns = parse_chat_text(text)
        self.assertEqual(turns[0], {"role": "user", "content": "Hello there."})
        self.assertEqual(turns[1], {"role": "assistant", "content": "Hi! How can I help?"})

    def test_json_export(self):
        data = [
            {"role": "user", "content": {"parts": ["Question"]}},
            {"role": "assistant", "content": {"parts": ["Answer"]}},
        ]
        turns = parse_chat_text(json.dumps(data))
        self.assertEqual(turns, [
            {"role": "user", "content": "Question"},
            {"role": "assistant", "content": "Answer"},
        ])

    def test_plain_roles(self):
        turns = parse_chat_text("User: one\nAssistant: two\nYou: three\nSOLUMA: four")
        self.assertEqual(len(turns), 4)
        self.assertEqual(turns[0]["role"], "user")
        self.assertEqual(turns[3]["role"], "assistant")

    @unittest.skipUnless(HAS_LANCEDB, "LanceDB not installed")
    def test_import_and_long_term_retrieval(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "memory"
            source = Path(tmp) / "chat.md"
            source.write_text("## User\nUnique keyword: marmalade.\n\n## Assistant\nNoted.", encoding="utf-8")
            count = import_chat_files([source], db)
            self.assertEqual(count, 1)
            result = retrieve("marmalade", db)
            self.assertIn("marmalade", result)
            self.assertIn("import/chat.md", result)
            append_chat(db, [{"role": "user", "content": "Remember lilac."}], "session")
            self.assertIn("lilac", retrieve("lilac", db))


if __name__ == "__main__":
    unittest.main()
