# Kindle PDF Transfer

A local macOS tool that converts uploaded PDFs into editable LaTeX and reflows the result onto a compact 6-inch Kindle-sized PDF.

**Pipeline:** PDF pages → OCR / vision transcription → editable `.tex` → XeLaTeX → 6-inch PDF.

## Features

- Streamlit web UI that runs locally on your Mac and works in Safari.
- AI vision OCR through an OpenAI-compatible Chat Completions API. Configure API Base URL, API Key, and vision-capable model in the sidebar.
- Local OCR fallback with Tesseract; text-based PDFs use their embedded text layer first.
- Editable LaTeX source between recognition and PDF compilation.
- Default page size: 90 × 120 mm, configurable for other 6-inch readers.
- Chinese typesetting through `ctexart`; mathematical packages included.
- API keys stay in the current app session and are not written to project files.

## Requirements

- macOS with Python 3.11 or newer.
- XeLaTeX (install MacTeX; `xelatex` must be available in Terminal).
- For local OCR: Tesseract and the language packs you need.

Install system dependencies with Homebrew:

```bash
brew install --cask mactex-no-gui
brew install tesseract tesseract-lang
```

If MacTeX is already installed, do not reinstall it. Ensure TeX binaries are on PATH:

```bash
export PATH="/Library/TeX/texbin:$PATH"
xelatex --version
```

## Run on macOS

```bash
git clone https://github.com/Curiosorium/kindle-pdf-transfer.git
cd kindle-pdf-transfer
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`) in Safari.

## AI OCR setup

Choose **AI 视觉模型** in the sidebar and fill in:

- **API Base URL**: for example, `https://api.openai.com/v1`; otherwise use the base URL supplied by your provider.
- **API Key**: your provider key.
- **Vision Model**: exact model identifier enabled for your account. It must accept image input and support the OpenAI-compatible `/chat/completions` endpoint.

The app sends each rendered PDF page image to the configured provider. Pages are processed separately to preserve reading order and reduce context overflow. Provider charges and data-handling policies apply. Do not upload confidential documents unless you are comfortable sending page images to that provider.

## Local OCR setup

Choose **本地 OCR**. Install Tesseract and required language data. The default language is Simplified Chinese + English (`chi_sim+eng`). Change it in the sidebar if needed.

Local OCR works best for ordinary prose. It does not reliably reconstruct mathematical notation, complex tables, or multi-column layouts. For scanned math books, use a vision model and proofread the generated LaTeX.

## Important limitations

OCR is not a lossless PDF conversion. Even a strong vision model can confuse minus signs, subscripts, superscripts, matrices, equation numbers, footnotes, and diagrams. The app exposes the complete `.tex` source for correction before compilation.

The first version reconstructs reading content and reflows it; it does not promise pixel-identical reproduction of the original page design. Figures and diagrams may need manual insertion or redrawing. AI-generated LaTeX is untrusted source and should be reviewed before compilation.

The default 90 × 120 mm page is a practical starting point for many 6-inch Kindle screens, not a universal device specification. Adjust dimensions, margins, and font size for your model.

## Troubleshooting

- **`xelatex: command not found`**: add `/Library/TeX/texbin` to PATH and restart Terminal.
- **`ctexart.cls not found`**: install a full MacTeX distribution or install the `ctex` package using TeX Live Manager.
- **Tesseract language error**: run `tesseract --list-langs` and install the missing language data.
- **AI 400 / unsupported image input**: check that the model supports vision and that the provider implements OpenAI-compatible image messages.
- **Compile errors**: inspect the error log and correct the editable LaTeX source in the app.

## Development

```bash
python -m unittest discover -s tests -v
```

License: MIT.
