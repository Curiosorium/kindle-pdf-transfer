from pathlib import Path
import unittest

from scripts.markdown_to_kindle_pdf import build_pandoc_command


class MarkdownToKindlePdfTests(unittest.TestCase):
    def test_builds_html_with_mathml_and_assets(self):
        command = build_pandoc_command(
            Path("/tmp/book.md"), Path("/tmp/book.html"),
            title="Topology", language="zh-CN", toc_depth=2,
        )
        self.assertIn("--to=html5", command)
        self.assertIn("--mathml", command)
        self.assertIn("--toc", command)
        self.assertIn("--toc-depth=2", command)
        self.assertIn("--metadata=title:Topology", command)
        self.assertIn("--resource-path=/tmp", command)


if __name__ == "__main__":
    unittest.main()
