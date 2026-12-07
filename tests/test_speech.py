import unittest

from soluma.defaults import DEFAULTS
from soluma.speech import parse_voice_list, preferred_voice, speak


class SpeechTests(unittest.TestCase):
    def test_empty_text_does_nothing(self):
        self.assertIsNone(speak(""))

    def test_missing_piper_config_is_reported(self):
        with self.assertRaises(ValueError):
            speak("hello", engine="piper")

    def test_voice_list_and_preference(self):
        voices = parse_voice_list("Katja|de-DE|Female\nAria|en-US|Female\n")
        self.assertEqual(voices, ["Katja (de-DE)", "Aria (en-US)"])
        self.assertEqual(preferred_voice(voices), "Aria (en-US)")
        self.assertEqual(preferred_voice(["Katja (de-DE)"]), "Katja (de-DE)")

    def test_defaults(self):
        self.assertEqual(DEFAULTS["timeout"], 600)
        self.assertEqual(DEFAULTS["max_tokens"], 8192)
        self.assertEqual(DEFAULTS["window_width"], 1400)
        self.assertEqual(DEFAULTS["window_height"], 900)
        self.assertTrue(DEFAULTS["auto_memory"])
        self.assertEqual(DEFAULTS["tts_engine"], "sapi")


if __name__ == "__main__":
    unittest.main()
