import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from text_processing import Normalizer, preserve_bullets, smart_join


class TextProcessingTest(unittest.TestCase):
    def test_normalization(self):
        normalizer = Normalizer(aliases={"wi-fi": "wifi", "生成 ai": "生成ai"})
        self.assertEqual(normalizer.compact("Ｗｉ－Ｆｉ  センシング"), "wifiセンシング")
        self.assertEqual(normalizer.compact("生成 AI"), "生成ai")

    def test_line_join(self):
        self.assertEqual(smart_join("ソフト", "ウェア"), "ソフトウェア")
        self.assertEqual(smart_join("Web", "API"), "Web API")

    def test_bullets(self):
        self.assertEqual(preserve_bullets("例：●A●B"), "例：\n●A\n●B")


if __name__ == "__main__":
    unittest.main()


def test_sanitize_control_characters_replaces_nul_and_c1_controls():
    from scripts.text_processing import sanitize_control_characters

    source = "発展途上国\x00 ため\x85 学習アプリ"
    cleaned = sanitize_control_characters(source)

    assert "\x00" not in cleaned
    assert "\x85" not in cleaned
    assert cleaned == "発展途上国  ため  学習アプリ"
