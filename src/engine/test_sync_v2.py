import json
import unittest
from pathlib import Path

# Mocking parts of the processor logic for unit testing
def get_audio_input(data):
    # This is the logic we want to test
    scenes = data.get('scenes', [])
    all_text = " ".join(s['text'] for s in scenes)
    return all_text

class TestSyncLogic(unittest.TestCase):
    def test_all_text_is_sum_of_scenes(self):
        test_data = {
            "script": "Script largo que no debería usarse",
            "scenes": [
                {"text": "Escena uno."},
                {"text": "Escena dos."}
            ]
        }
        expected = "Escena uno. Escena dos."
        self.assertEqual(get_audio_input(test_data), expected)
        print(f"Test OK: El audio usará '{expected}' ignorando el script.")

if __name__ == "__main__":
    unittest.main()
