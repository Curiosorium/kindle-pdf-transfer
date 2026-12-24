import unittest
import fitz

from kindle_transfer import (
    _parse_vision_response,
    build_tex_document,
    compile_tex,
    extract_pdf_pages,
    process_pages,
    validate_pdf,
)


class KindleTransferTests(unittest.TestCase):
    def test_tex_uses_kindle_page_and_chinese_typesetting(self):
        tex = build_tex_document(["第一段。", r"第二段 $x^2$。"], 90, 135, 9.5, 7)
        self.assertIn("paperwidth=90mm", tex)
        self.assertIn("paperheight=135mm", tex)
        self.assertIn("ctexart", tex)
        self.assertIn(r"\songti", tex)
        self.assertIn(r"\fontsize{9.5pt}{11.59pt}", tex)
        self.assertIn(r"\fancyhf", tex)
        self.assertIn("第一段。", tex)

    def test_source_pages_reflow_without_forced_page_breaks(self):
        tex = build_tex_document(["第一页文字", "第二页文字"])
        self.assertNotIn(r"\clearpage", tex)
        self.assertLess(tex.index("第一页文字"), tex.index("第二页文字"))

    def test_vision_json_contract(self):
        result = _parse_vision_response('{"latex":"标题\\\\n正文","figures":[]}')
        self.assertEqual(result["latex"], "标题\\n正文")
        self.assertEqual(result["figures"], [])

    def test_local_text_pdf_pipeline_returns_fragments_and_assets(self):
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "A subset is contained in B.")
        raw = doc.tobytes()
        pages = extract_pdf_pages(raw, dpi=120)
        fragments, assets = process_pages(pages, mode="local")
        self.assertEqual(len(fragments), 1)
        self.assertIn("subset", fragments[0])
        self.assertEqual(assets, {})

    def test_rejects_unsafe_tex_file_input(self):
        with self.assertRaises(ValueError):
            compile_tex(r"\input{/etc/passwd}")

    def test_rejects_non_pdf(self):
        with self.assertRaises(ValueError):
            validate_pdf(b"not a pdf")


if __name__ == "__main__":
    unittest.main()
