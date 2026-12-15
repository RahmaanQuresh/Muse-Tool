import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from md_link_check import anchors_in, check_tree, slugify


class SlugifyTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_punctuation_and_code(self):
        self.assertEqual(slugify("Using `git push`!"), "using-git-push")

    def test_duplicate_headings_get_suffixes(self):
        anchors = anchors_in("# Notes\n\n## Notes\n\n## Notes\n")
        self.assertEqual(anchors, {"notes", "notes-1", "notes-2"})


class CheckTreeTests(unittest.TestCase):
    def make_tree(self, files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for name, content in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def test_clean_tree_passes(self):
        root = self.make_tree({
            "index.md": "# Home\n\nSee [guide](docs/guide.md#setup) and [top](#home).\n",
            "docs/guide.md": "# Guide\n\n## Setup\n\nBack [home](../index.md).\n",
        })
        self.assertEqual(check_tree(root), [])

    def test_broken_link_and_missing_anchor_reported(self):
        root = self.make_tree({
            "index.md": "# Home\n\n[gone](nope.md)\n[bad anchor](other.md#missing)\n",
            "other.md": "# Other\n",
        })
        problems = check_tree(root)
        self.assertEqual(len(problems), 2)
        self.assertIn("broken link", problems[0])
        self.assertIn("missing anchor", problems[1])

    def test_external_and_code_links_ignored(self):
        root = self.make_tree({
            "index.md": (
                "# Home\n\n[web](https://example.com/x) [mail](mailto:a@example.com)\n"
                "`[not a link](nope.md)`\n\n```\n[also not](nope.md)\n```\n"
            ),
        })
        self.assertEqual(check_tree(root), [])


if __name__ == "__main__":
    unittest.main()
