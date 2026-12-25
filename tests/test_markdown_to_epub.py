from __future__ import annotations

import unittest
from pathlib import Path

from scripts.markdown_to_epub import build_command


class MarkdownToEpubCommandTests(unittest.TestCase):
    def test_default_epub3_command(self):
        command = build_command(Path("/tmp/book.md"), Path("/tmp/book.epub"))
        self.assertIn("--to=epub3", command)
        self.assertIn("--standalone", command)
        self.assertIn("--toc", command)
        self.assertIn("--from=markdown+tex_math_dollars+raw_tex", command)

    def test_epub2_metadata_and_css(self):
        command = build_command(
            Path("/tmp/book.md"),
            Path("/tmp/book.epub"),
            epub_version="2",
            title="测试书",
            author="作者",
            language="zh-TW",
            toc_depth=2,
            css=Path("/tmp/book.css"),
        )
        self.assertIn("--to=epub2", command)
        self.assertIn("--metadata=title:测试书", command)
        self.assertIn("--metadata=author:作者", command)
        self.assertIn("--metadata=lang:zh-TW", command)
        self.assertIn("--toc-depth=2", command)
        self.assertIn("--css", command)


if __name__ == "__main__":
    unittest.main()
