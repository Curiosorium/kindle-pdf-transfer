# Markdown → EPUB → AZW3/MOBI

This project uses [Pandoc](https://github.com/jgm/pandoc) for Markdown-to-EPUB conversion. Pandoc is an external system dependency and is **not bundled** in this repository.

## Install Pandoc (macOS)

```bash
brew install pandoc
pandoc --version
```

Official installation guide: https://pandoc.org/installing.html

## Convert MinerU Markdown to EPUB

From the repository root:

```bash
python scripts/markdown_to_epub.py "/path/to/book.md"
```

The output is written beside the Markdown file as `book.epub`. The converter:
- produces EPUB 3 by default;
- creates a table of contents (up to heading level 3);
- reads Pandoc YAML metadata at the top of the Markdown file;
- keeps relative images/resources resolvable from the Markdown file's directory;
- accepts standard dollar-delimited LaTeX math and raw TeX in Markdown.

Optional metadata:

```bash
python scripts/markdown_to_epub.py book.md \
  --title "Book title" \
  --author "Author" \
  --language zh-CN \
  --toc-depth 3
```

If your existing EPUB → AZW3/MOBI tool has trouble reading EPUB 3, try EPUB 2:

```bash
python scripts/markdown_to_epub.py book.md --epub-version 2
```

Optional stylesheet:

```bash
python scripts/markdown_to_epub.py book.md --css kindle.css
```

## End-to-end workflow

```text
PDF
  ↓ MinerU
Markdown + images
  ↓ scripts/markdown_to_epub.py (Pandoc)
EPUB 3 (or EPUB 2)
  ↓ your existing EPUB → AZW3/MOBI converter
AZW3 / MOBI
```

## Important quality notes

- Keep MinerU's extracted image files beside the Markdown file (or preserve their relative paths). Pandoc packages referenced images into the EPUB.
- Pandoc preserves Markdown structure and math syntax, but conversion is not a guarantee of Kindle-perfect rendering. Inspect equations, tables, footnotes, captions, and image placement on a sample book before batch conversion.
- Pandoc does not itself create AZW3 or MOBI. It creates EPUB; the final step remains your existing converter.
- Pandoc is licensed GPL-2.0-or-later. Installing it separately avoids copying or redistributing its binary in this repository.
