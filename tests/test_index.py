import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SearchIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((ROOT / "docs/data/meta.json").read_text(encoding="utf-8"))
        cls.chunks = json.loads((ROOT / "docs/data/search-index.json").read_text(encoding="utf-8"))

    def test_laboratory_boundaries(self):
        self.assertEqual(self.meta["laboratoryCount"], 46)
        self.assertEqual(self.meta["teachers"][0], "石尾隆")
        self.assertEqual(self.meta["teachers"][-1], "リヴァーズ・ダミアン(コース外)")

    def test_document_order(self):
        orders = [chunk["documentOrder"] for chunk in self.chunks]
        self.assertEqual(orders, list(range(len(orders))))

    def test_cross_page_join(self):
        matched = [
            chunk for chunk in self.chunks
            if chunk["teacher"] == "石尾隆"
            and chunk["startPage"] == 2
            and chunk["endPage"] == 3
        ]
        self.assertTrue(matched)
        self.assertIn("実行環境の更新", matched[0]["text"])

    def test_system_and_development_are_search_terms(self):
        terms = {term for chunk in self.chunks for term in chunk["searchTerms"]}
        self.assertIn("システム", terms)
        self.assertIn("開発", terms)


    def test_public_glossary_contains_configured_statuses(self):
        import yaml

        glossary = json.loads((ROOT / "docs/data/glossary.json").read_text(encoding="utf-8"))
        config = yaml.safe_load((ROOT / "config/config.yaml").read_text(encoding="utf-8"))
        allowed = set(config["glossary"].get("publish_statuses", ["approved"]))
        # The Colab v3 workflow can also publish generated drafts when explicitly enabled.
        allowed.add("generated")

        self.assertEqual(self.meta["glossaryCount"], len(glossary))
        self.assertTrue(glossary)
        self.assertTrue(all(entry.get("status") in allowed for entry in glossary))

    def test_source_link_points_to_internal_hope_page(self):
        self.assertEqual(
            self.meta["sourceUrl"],
            "https://hope.fun.ac.jp/mod/page/view.php?id=125139",
        )
        self.assertNotIn("sourcePdf", self.meta)


if __name__ == "__main__":
    unittest.main()
