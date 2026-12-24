import unittest

from kindle_transfer import build_tex_document, validate_pdf


class KindleTransferTests(unittest.TestCase):
    def test_tex_has_compact_page_geometry_and_chinese_support(self):
        tex = build_tex_document(["Hello $x^2$"], 90, 120, 9, 7)
        self.assertIn(r"paperwidth=90mm", tex)
        self.assertIn(r"paperheight=120mm", tex)
        self.assertIn(r"ctexart", tex)
        self.assertIn(r"Hello $x^2$", tex)

    def test_rejects_non_pdf(self):
        with self.assertRaises(ValueError):
            validate_pdf(b"not a pdf")


if __name__ == "__main__":
    unittest.main()
