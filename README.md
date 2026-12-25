# Kindle PDF Transfer

将普通 PDF、扫描版 PDF 转换为可编辑 LaTeX，再重排为适合 6 英寸 Kindle 阅读的 PDF。应用在本机运行，支持 Safari。

**工作流：** PDF 上传 → 文档 OCR 与公式识别 → LaTeX 内容重建 → 人工校对 → XeLaTeX 编译 → Kindle PDF。

## 当前功能

- **AI 视觉 OCR**：通过 OpenAI-compatible Chat Completions API 逐页识别中文、英文、数学公式、标题、列表和表格。
- **传统本地 OCR**：优先读取 PDF 内嵌文本；扫描页可使用 Tesseract OCR。普通文本效果较好，数学公式识别能力有限。
- **LaTeX 中间稿**：识别后可在网页中编辑完整 LaTeX，再编译 PDF。
- **插图保留**：视觉模型返回图像区域坐标后，程序从原始页面渲染图中裁切插图，并在 LaTeX 对应位置插入。复杂图文混排仍需人工检查。
- **Kindle 页面**：默认 90 × 135 mm，可在界面调整；默认 9.5 pt 宋体风格、段落缩进、连续重排、页眉细线和小页码。

## Native OCR backend evaluation

The current development baseline is **MinerU 4.5.1 Basic**, installed from the official upstream tag in an isolated Python environment. It supports local PDF parsing, Chinese/English OCR, layout, tables, figures and mathematical formula recognition, with Apple Silicon / MPS support documented upstream.

The backend is being evaluated independently before it replaces any existing app workflow. See [the repository comparison and implementation plan](docs/MINERU_BACKEND_EVALUATION.md).

### Install the official MinerU source

```bash
bash scripts/setup_mineru.sh
```

This clones the official `mineru-4.5.1-released` tag into the ignored `third_party/MinerU` directory, installs it into `.venvs/mineru`, and downloads/verifies the Basic model tier. Python 3.12 is preferred; Python 3.11–3.14 is supported by upstream.

### Check the local environment

```bash
.venvs/mineru/bin/python scripts/check_mineru.py
```

### Parse a complete PDF locally

```bash
.venvs/mineru/bin/python scripts/run_mineru.py input.pdf -o output.md
```

The wrapper explicitly selects all PDF pages and the Basic tier. It does not call the MinerU hosted service. The first setup downloads several hundred MB of small OCR/formula models. Standard adds a local VLM and should only be tested after Basic works.

**Important:** MinerU currently produces Markdown / structured document output. It does not replace this project's custom Kindle page layout, editable LaTeX review, or XeLaTeX compilation. The integration layer must preserve figures, reading order, formulas, tables and page references.

## System requirements

- macOS Apple Silicon; current development target is M4 / 32GB unified memory.
- Main app: Python 3.11+.
- MinerU backend: isolated Python 3.11–3.14 environment.
- XeLaTeX for final PDF generation.
- Homebrew / Git for optional local model setup.

If TeX is not installed:

```bash
brew install --cask mactex-no-gui
```

For MacTeX Basic, install Chinese typesetting packages if missing:

```bash
sudo tlmgr install ctex fandol
```

Check TeX:

```bash
export PATH="/Library/TeX/texbin:$PATH"
xelatex --version
```

## Install and run the application

```bash
git clone https://github.com/Curiosorium/kindle-pdf-transfer.git
cd kindle-pdf-transfer
bash run.sh
```

Open the Streamlit local address in Safari, usually `http://localhost:8501`.

## Existing recognition modes

### API vision OCR

Configure API Base URL, API Key and a vision-capable model. Page images are sent to the configured provider; providers may charge for usage.

### Traditional local OCR

Select the local OCR option. Scanned pages require Tesseract and the corresponding language packs. This mode is useful for ordinary text but cannot reliably reconstruct complex formulas, matrices or page layout.

## Kindle page layout

Output defaults to 90 × 135 mm as a starting point for a 6-inch reading screen. The UI allows the page size to be adjusted.

- Chinese body text uses a Song-style font where available.
- Default body size is 9.5 pt.
- Source PDF pages are processing units, not forced output page breaks.
- Formula content uses LaTeX math environments.
- Figures are cropped and inserted at detected positions when the recognition path provides figure coordinates.

## Quality boundary

OCR is not lossless. Minus signs, subscripts, superscripts, matrices, equation numbers, footnotes and captions can be misrecognized. Always inspect the editable LaTeX before relying on the generated PDF.

## License

The upstream MinerU source is governed by its own MinerU license, based on Apache-2.0 with additional terms. Keep the full upstream checkout and notices intact. Review those terms before redistributing a bundled application or providing an online service based on MinerU.

See [LICENSE](LICENSE).


## Markdown → EPUB → AZW3/MOBI

MinerU Markdown can now be converted to EPUB with Pandoc, then passed to your existing EPUB → AZW3/MOBI tool:

```bash
brew install pandoc
python scripts/markdown_to_epub.py "/path/to/book.md"
```

EPUB 3 is the default. If the downstream Kindle converter is incompatible, use `--epub-version 2`. The converter packages relative images and creates a table of contents. See [the complete guide](docs/MARKDOWN_TO_EPUB.md) for metadata, math, CSS, and troubleshooting.


## Markdown → 6-inch Kindle PDF (direct)

Markdown can also be rendered directly to a fixed-size PDF without passing through EPUB:

```bash
npm install
python -m pip install -r requirements.txt
brew install pandoc pango
python scripts/markdown_to_kindle_pdf.py "/path/to/book.md"
```

The default page is 90 × 135 mm with narrow 3.5 mm horizontal and 4.5 mm vertical margins. Pandoc creates HTML with MathML; MathJax converts each formula to standalone SVG; WeasyPrint paginates the result into PDF. Text remains selectable while formulas are vector graphics. See [the full guide](docs/MARKDOWN_TO_KINDLE_PDF.md) for installation, options, and limitations.
