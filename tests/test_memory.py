import unittest

from soluma.memory import chunk_text


class MemoryTests(unittest.TestCase):
    def test_chunking(self):
        text = " ".join(f"wort{i}" for i in range(1000))
        chunks = chunk_text(text, size=100)
        self.assertEqual(len(chunks), 10)
        self.assertEqual(chunks[0].split()[0], "wort0")
        self.assertEqual(chunks[-1].split()[-1], "wort999")

    def test_short_text_is_dropped(self):
        self.assertEqual(chunk_text("kurz"), [])


if __name__ == "__main__":
    unittest.main()
