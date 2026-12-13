import json
import tempfile
import unittest
from pathlib import Path

from menu_feed import PublishError, publish_day


class MenuFeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "data" / "洞察").mkdir(parents=True)
        (self.root / "日报").mkdir()
        self.day = "2026-12-01"
        self.write("data/2026-12-01.json", {
            "date": self.day,
            "trending": [
                {"name": "owner/second", "url": "https://github.com/owner/second", "lang": "Python", "stars": 80, "stars_gained": 5, "desc": "Second project"},
                {"name": "owner/first", "url": "https://github.com/owner/first", "lang": "Swift", "stars": 100, "stars_gained": 12, "desc": "First project"},
            ],
        })
        self.write("data/洞察/2026-12-01.json", {"highlights": [{}], "trends": [{}], "opportunities": [{}]})
        self.write("data/zh.json", {"owner/first": "第一个项目", "owner/second": "第二个项目"})
        self.write("data/待翻译.json", {})
        self.write("data/menu_copy/2026-12-01.json", {
            "owner/first": {"analogy": "像第一本手册", "fact": "第一个项目的实际功能"},
            "owner/second": {"analogy": "像第二本手册", "fact": "第二个项目的实际功能"},
        })
        (self.root / "日报" / "2026-12-01.html").write_text("<html></html>")

    def write(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False))

    def test_publish_sorts_and_freezes_day(self):
        path = publish_day(self.root, self.day)
        data = json.loads(path.read_text())
        self.assertEqual(data["date"], self.day)
        self.assertEqual([x["name"] for x in data["entries"]], ["owner/first", "owner/second"])
        self.assertEqual(data["entries"][0]["analogy"], "像第一本手册")
        self.assertEqual(data["entries"][0]["stars_gained"], 12)
        self.write("data/menu_copy/2026-12-01.json", {})
        self.assertEqual(path.read_text(), publish_day(self.root, self.day).read_text())

    def test_incomplete_day_cannot_be_published(self):
        self.write("data/待翻译.json", {"owner/first": "First project"})
        with self.assertRaisesRegex(PublishError, "待翻译"):
            publish_day(self.root, self.day)
        self.assertFalse((self.root / "data/menu_feed/2026-12-01.json").exists())

    def test_missing_explanation_blocks_new_day(self):
        self.write("data/menu_copy/2026-12-01.json", {"owner/first": {"fact": "第一个项目"}})
        with self.assertRaisesRegex(PublishError, "owner/second"):
            publish_day(self.root, self.day)

    def test_non_github_url_is_rejected(self):
        source = json.loads((self.root / "data/2026-12-01.json").read_text())
        source["trending"][0]["url"] = "https://github.com.example.org/owner/second"
        self.write("data/2026-12-01.json", source)
        with self.assertRaisesRegex(PublishError, "owner/second"):
            publish_day(self.root, self.day)

    def test_backfill_uses_neutral_fallback_when_translation_is_missing(self):
        (self.root / "data/menu_copy/2026-12-01.json").unlink()
        self.write("data/zh.json", {"owner/first": "第一个项目"})
        path = publish_day(self.root, self.day, allow_fallback=True)
        data = json.loads(path.read_text())
        self.assertEqual(data["entries"][0]["fact"], "第一个项目")
        self.assertEqual(data["entries"][1]["fact"], "暂无可靠中文介绍，请打开项目查看原文")
        self.assertTrue(data["entries"][1]["needs_review"])


if __name__ == "__main__":
    unittest.main()
