import unittest

from e32.vision import unique


class VisionTests(unittest.TestCase):
    def test_one(self):
        item = dict(text="Settings", confidence=.97, x=12, y=33)
        self.assertEqual(unique([item], "Settings"), (12, 33))

    def test_ambiguity(self):
        item = dict(text="Settings", confidence=.97, x=12, y=33)
        for matches in [[], [item, item], [dict(item, confidence=.64)], [dict(item, text="Setting")]]:
            with self.assertRaises(ValueError):
                unique(matches, "Settings")
