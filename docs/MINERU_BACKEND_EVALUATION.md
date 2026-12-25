# OCR backend evaluation — 2026-12-25

## Decision

Use **MinerU 4.5.1 Basic** as the first end-to-end local PDF parsing baseline on the target Apple Silicon Mac. Keep the existing Kindle page-layout and XeLaTeX export code; MinerU replaces only the document-understanding stage after it passes the local benchmark.

Do not make UniMERNet the primary full-document engine. It is a formula-image recognizer, not a complete PDF structure parser, and its upstream repository has had no code commit since 2025-09-28 in the current snapshot. It can remain a specialist comparison model if the benchmark shows a clear advantage on formula crops.

## Candidate comparison

Snapshot of GitHub metadata checked on 2026-12-25. Star counts and activity change over time.

| Repository | Stars | Latest observed code push | Code license / terms | Apple Silicon / math relevance |
|---|---:|---|---|---|
| opendatalab/MinerU | 85,656 | 2026-12-24 | MinerU license based on Apache-2.0 with additional terms | Official docs state macOS Apple Silicon acceleration; built-in formula detection and recognition; PDF → Markdown/JSON |
| datalab-to/marker | 41,339 | 2026-12-23 | Code Apache-2.0; model weights modified OpenRAIL-M | CPU/MPS and Apple Silicon path; equations, inline math, tables, figures |
| datalab-to/surya | 21,692 | 2026-12-23 | Code Apache-2.0; model weights modified OpenRAIL-M | Apple Silicon via llama.cpp/Metal; Surya 2.5 emits inline math as KaTeX-compatible LaTeX |
| breezedeus/Pix2Text | 3,309 | 2026-08-23 | MIT | Small-model integrated text/layout/table/formula extraction; promising lighter fallback |
| facebookresearch/nougat | 10,099 | 2025-02-21 | Code MIT; weights CC-BY-NC | Academic-paper parser with LaTeX, but upstream says Chinese/Japanese are unsupported |
| lukas-blecher/LaTeX-OCR | 16,652 | 2025-01-18 | MIT | Equation image → LaTeX only; not a complete PDF parser |
| opendatalab/UniMERNet | 519 | 2025-09-28 | Apache-2.0 | Strong specialist formula-image → LaTeX model, but low recent repository activity |

## Why MinerU first

1. It handles whole PDFs and scans rather than requiring manual formula crops.
2. It has separate formula detection and formula recognition stages, plus text, layout, tables and figures.
3. The official 4.5 docs explicitly describe Apple Silicon / MPS. On Apple Silicon the automatic small-model backend is Torch/MPS; the VLM engine is llama.cpp/Metal.
4. The Basic tier runs small local models without the extra VLM. The official docs list the ONNX model bundle at roughly 433 MB and the Torch bundle at roughly 412 MB; the formula recognition component has additional model files. This is a better first validation target than downloading the larger Standard VLM stack.
5. The upstream repository has an active release cadence and extensive tests. The 4.5.1 release was published 2026-12-24.

The 85k-star count is a popularity signal, not proof of accuracy on our exact textbook corpus. MinerU's published benchmark results are upstream-reported and must be independently checked against our own sample PDFs.

## Why not simply choose the highest-star model

- **Marker** is a serious alternative. It has a large community, recent releases and a fast CPU/MPS mode. Its README states that inline math recognition in fast mode needs `--force_ocr` or `--ocr_inline_math`. Its code is Apache-2.0, but its model weights have a separate modified OpenRAIL-M license.
- **Surya 2.5** is also a serious alternative and has current Apple Silicon support. Its output already contains inline formula LaTeX. Its model weights have a separate modified OpenRAIL-M license. It can be benchmarked as a standalone alternative to MinerU.
- **Pix2Text** has an MIT license and integrates text, layout, tables and math. It is a useful lightweight fallback/independent comparator. Its last observed upstream push is older than MinerU, Marker and Surya.
- **UniMERNet** is formula-only. The current repository activity is weaker than the other candidates, so it should not be the only OCR architecture we build around.
- **Nougat** is optimized for academic documents but its own README warns that Chinese and Japanese do not work. It is therefore not a suitable primary parser for Chinese textbooks.

## Implementation boundary

This project needs to preserve its own output pipeline:

1. MinerU reads the PDF and produces Markdown / structured output.
2. We preserve the original page images and figure assets.
3. A normalization layer converts MinerU output into our internal document model, preserving headings, paragraphs, tables, inline math, display math, captions and image references.
4. The existing Kindle layout engine converts that document model into editable LaTeX.
5. XeLaTeX compiles the final small-page PDF.

Do not replace the Kindle layout engine with MinerU. Do not directly dump Markdown to PDF and call that complete.

## Local validation plan

Use the Basic tier first, then compare Standard only if necessary. Build a small fixed test set with:
- born-digital Chinese mathematical textbook pages;
- scanned Chinese textbook pages;
- pages with inline formulas and display equations;
- matrices, aligned equations and multi-line derivations;
- tables, diagrams and figure captions;
- multi-column and mixed Chinese/English notation.

Measure separately:
- character error rate for prose;
- formula exact-match and CDM for formulas;
- structural preservation (heading, paragraph, table, figure, reading order);
- missing/duplicated blocks;
- elapsed time per page;
- peak unified-memory use;
- whether any fallback moved work to CPU.

Do not tune the model against the test set. Keep a held-out set for final comparison.

## License and provenance

Do not copy large source trees into this repository. The setup script clones the official MinerU release tag into an ignored local `third_party/MinerU` directory and installs it in an isolated environment. Its license and notices remain with that checkout.

MinerU's current license is Apache-2.0-based with additional terms, including an attribution obligation when offering an online service based on MinerU. Review the exact upstream license before redistributing a bundled build or exposing a hosted service. Keep model-weight licenses and upstream notices intact.

## Upstream references

- https://github.com/opendatalab/MinerU
- https://github.com/datalab-to/marker
- https://github.com/datalab-to/surya
- https://github.com/breezedeus/Pix2Text
- https://github.com/opendatalab/UniMERNet
- https://github.com/facebookresearch/nougat
- https://github.com/lukas-blecher/LaTeX-OCR
