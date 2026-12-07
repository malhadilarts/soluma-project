import unittest

from soluma.checks import CHECKS


class CheckTests(unittest.TestCase):
    def test_all_checks_pass_in_repository_state(self):
        for name, function in CHECKS:
            with self.subTest(check=name):
                passed, message = function()
                self.assertTrue(passed, f"{name}: {message}")


if __name__ == "__main__":
    unittest.main()
