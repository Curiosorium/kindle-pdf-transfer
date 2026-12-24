# Kindle PDF Transfer

将普通 PDF、扫描版 PDF 转换为可编辑 LaTeX，再重排为适合 6 英寸 Kindle 阅读的 PDF。应用在本机运行，支持 Safari。

**工作流：** PDF 上传 → OCR / 数学公式识别 → LaTeX 内容重建 → 人工校对 → XeLaTeX 编译 → Kindle PDF。

## 当前功能

- **AI 视觉 OCR**：通过 OpenAI-compatible Chat Completions API 逐页识别中文、英文、数学公式、标题、列表和表格。
- **传统本地 OCR**：优先读取 PDF 内嵌文本；扫描页可使用 Tesseract OCR。普通文本效果较好，数学公式识别能力有限。
- **LaTeX 中间稿**：识别后可在网页中编辑完整 LaTeX，再编译 PDF。
- **插图保留**：AI 识别模式要求模型返回图像区域坐标，程序从原始页面渲染图中裁切插图，并在 LaTeX 对应位置插入。复杂图文混排仍需人工检查。
- **Kindle 页面**：默认 90 × 135 mm，可在界面调整；默认 9.5 pt 宋体风格、段落缩进、连续重排、页眉细线和小页码。

## Native local model development

The native model stack is being introduced in phases. Phase 01 adds isolated setup and inference adapters for:

- **Surya 2.5** — document OCR, layout, reading order and table recognition.
- **UniMERNet Small** — formula image to LaTeX recognition.

No Ollama, hosted API, API key or paid inference service is required. Model weights are downloaded once and stored locally; do not commit them to Git.

See [Phase 01 setup and validation guide](docs/LOCAL_MODEL_PHASE_01.md).

**Important:** Phase 01 is a standalone model bring-up. It does not yet replace the existing Streamlit OCR flow or automatically connect Surya equation blocks to UniMERNet. That integration is Phase 02, after local runtime validation on the target Mac.

## System requirements

- macOS on Apple Silicon (the current development target is M4 with 32 GB unified memory).
- Python 3.11+ for the main application.
- Dedicated model environments are created separately by the Phase 01 setup script.
- XeLaTeX for PDF generation.
- Homebrew and Git for local model setup.

If TeX is not installed:

```bash
brew install --cask mactex-no-gui
```

For MacTeX Basic, install the Chinese typesetting packages if they are missing:

```bash
sudo tlmgr install ctex fandol
```

Check:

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

## Existing OCR modes

### API vision OCR

Configure the API Base URL, API Key and a vision-capable model. Page images are sent to the provider configured by the user; providers may charge for usage.

### Traditional local OCR

Select the local OCR option. Scanned pages require Tesseract and the corresponding language packs. This mode is useful for ordinary text but cannot reliably reconstruct complex mathematical notation, matrices or page layout.

## Kindle page layout

Output defaults to 90 × 135 mm as a starting point for a 6-inch reading screen. The UI allows the page size to be adjusted.

- Chinese body text uses a Song-style font where available.
- Default body size is 9.5 pt.
- Source PDF pages are processing units, not forced output page breaks.
- Formula content uses LaTeX math environments.
- Figures are cropped and inserted at their detected positions when the recognition path provides figure coordinates.

## Quality boundary

OCR is not lossless. Minus signs, subscripts, superscripts, matrices, equation numbers, footnotes and captions can be misrecognized. Always inspect the editable LaTeX before relying on the generated PDF.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

See [LICENSE](LICENSE).
