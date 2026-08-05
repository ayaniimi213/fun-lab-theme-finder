import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from morphology import MecabAnalyzer
from text_processing import Normalizer


class FakeTagger:
    last_args = None

    def __init__(self, args):
        FakeTagger.last_args = args

    def parse(self, text):
        return "EOS\n"


class MecabAnalyzerTest(unittest.TestCase):
    def test_custom_dictionary_disables_mecabrc(self):
        with TemporaryDirectory() as temp_dir:
            dictionary = Path(temp_dir)
            for name in ["dicrc", "sys.dic", "unk.dic", "char.bin", "matrix.bin"]:
                (dictionary / name).write_bytes(b"x")

            fake_module = types.SimpleNamespace(Tagger=FakeTagger)
            with patch.dict(sys.modules, {"MeCab": fake_module}):
                MecabAnalyzer(
                    dictionary_path=str(dictionary),
                    target_pos={"名詞"},
                    stopwords=set(),
                    normalizer=Normalizer(),
                )

            self.assertIn("-r /dev/null", FakeTagger.last_args)
            self.assertIn(f"-d {dictionary}", FakeTagger.last_args)

    def test_incomplete_dictionary_has_clear_error(self):
        with TemporaryDirectory() as temp_dir:
            fake_module = types.SimpleNamespace(Tagger=FakeTagger)
            with patch.dict(sys.modules, {"MeCab": fake_module}):
                with self.assertRaisesRegex(RuntimeError, "dictionary directory is incomplete"):
                    MecabAnalyzer(
                        dictionary_path=temp_dir,
                        target_pos={"名詞"},
                        stopwords=set(),
                        normalizer=Normalizer(),
                    )


if __name__ == "__main__":
    unittest.main()


def test_regex_fallback_accepts_nul_containing_text():
    from scripts.morphology import RegexFallbackAnalyzer
    from scripts.text_processing import Normalizer

    analyzer = RegexFallbackAnalyzer(set(), Normalizer(), min_length=2)
    result = analyzer.analyze("画像認識\x00 システム開発")

    assert result
    assert all("\x00" not in item.surface for item in result)
