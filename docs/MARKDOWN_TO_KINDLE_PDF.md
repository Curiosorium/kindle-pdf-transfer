# Markdown → 6-inch Kindle PDF

This module converts Markdown directly to a fixed-page PDF. It does not pass through EPUB.

## Rendering pipeline

1. Pandoc converts Markdown and TeX math to standalone HTML with MathML.
2. MathJax 3 converts each MathML expression to standalone SVG.
3. WeasyPrint paginates HTML/CSS to a 90 × 135 mm PDF.
4. PDF text remains selectable; math is embedded as vector SVG.

## Install

System dependencies on macOS:

```bash
brew install pandoc pango
npm install
python3 -m pip install -r requirements-kindle-pdf.txt
```

WeasyPrint's native dependencies vary by macOS version. Follow its current installation guide if pip reports a missing Pango or related library: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation

Node.js 20+ is required for MathJax. The pinned MathJax dependency is installed locally by npm.

## Convert

```bash
python scripts/markdown_to_kindle_pdf.py "/path/to/book.md"
```

Default output: `book.kindle-6inch.pdf`. The default layout uses narrow 3.5 mm horizontal margins and 4.5 mm vertical margins; the content area is not constrained by Pandoc's default maximum body width.

Optional controls:

```bash
python scripts/markdown_to_kindle_pdf.py book.md \
  --width-mm 90 --height-mm 135 --margin-x-mm 3.5 --margin-y-mm 4.5 --font-size 10.5 \
  --title "Topology" --toc-depth 3
```

Keep image assets beside the Markdown file and preserve relative paths. Pandoc packages them into its HTML output; WeasyPrint resolves them relative to the source directory.

## SVG math and limitations

MathML is rendered to standalone SVG paths by MathJax, avoiding reliance on the target reader's MathML support. Formula appearance is vector-sharp, but SVG formulas are not ordinary selectable text. Body text remains selectable.

The first version targets Pandoc's standard dollar-delimited TeX math and MathML output. It should be validated against representative inline/display formulas, matrices, aligned equations, Chinese text, tables, footnotes, and image references. Very long equations may need manual line breaking. EPUB-only CSS and navigation semantics are not automatically carried into this Markdown route.

## Page profile

Default physical page size is 90 × 135 mm (3:4 portrait), with 3.5 mm left/right margins, 4.5 mm top/bottom margins, and 10.5 pt body text. This is a starting profile, not a claim that every Kindle firmware displays the PDF edge-to-edge; verify on the actual device.
