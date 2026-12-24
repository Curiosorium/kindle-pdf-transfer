from __future__ import annotations

import base64
import io
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

import fitz
import requests
from PIL import Image


def validate_pdf(data: bytes) -> int:
    if not data.startswith(b"%PDF"):
        raise ValueError("上传内容不是有效的 PDF 文件。")
    doc = fitz.open(stream=data, filetype="pdf")
    if doc.page_count < 1:
        raise ValueError("PDF 没有页面。")
    return doc.page_count


def extract_pdf_pages(data: bytes, dpi: int = 200) -> list[dict]:
    """Render pages for visual OCR while retaining any embedded text as context."""
    doc = fitz.open(stream=data, filetype="pdf")
    pages = []
    matrix = fitz.Matrix(dpi / 72, dpi / 72)
    for index, page in enumerate(doc):
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=92, optimize=True)
        pages.append({
            "number": index + 1,
            "image": buffer.getvalue(),
            "text": page.get_text("text").strip(),
            "width": image.width,
            "height": image.height,
        })
    return pages


def _clean_latex_fragment(content: str) -> str:
    content = re.sub(r"^\s*`{3}(?:latex|tex)?\s*", "", content, flags=re.I)
    content = re.sub(r"\s*`{3}\s*$", "", content)
    content = re.sub(r"\\documentclass(?:\[[^]]*\])?\{[^}]*\}", "", content)
    content = re.sub(r"\\usepackage(?:\[[^]]*\])?\{[^}]*\}", "", content)
    content = content.replace("\\begin{document}", "").replace("\\end{document}", "")
    return content.strip()


def _parse_vision_response(content: str) -> dict:
    """Accept the structured JSON contract, with plain-LaTeX fallback for compatible APIs."""
    cleaned = content.strip()
    cleaned = re.sub(r"^\s*`{3}(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*`{3}\s*$", "", cleaned)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict) and isinstance(data.get("latex"), str):
            return data
    except json.JSONDecodeError:
        pass
    return {"latex": _clean_latex_fragment(content), "figures": []}


def _call_vision_model(page: dict, api_base: str, api_key: str, model: str) -> tuple[str, dict[str, bytes]]:
    endpoint = api_base.rstrip("/") + "/chat/completions"
    image_url = "data:image/jpeg;base64," + base64.b64encode(page["image"]).decode("ascii")
    prompt = f"""
You are a careful book-page OCR and LaTeX reconstruction engine. This is page {page['number']} of a book.
Return ONLY one valid JSON object with exactly these top-level keys:
{{
  "latex": "LaTeX body fragment",
  "figures": [
    {{"id": "figure_1", "bbox": [x0, y0, x1, y1]}}
  ]
}}
Rules:
- Transcribe every readable Chinese/English word faithfully. Do not summarize, translate, modernize, or invent.
- Preserve reading order, headings, paragraph boundaries, emphasis, lists, tables, mathematical symbols, subscripts, superscripts and equation alignment.
- Use standard LaTeX math: inline math with $...$, display math with \[...\] or equation environments.
- Use \section* or \subsection* for visible headings; keep heading hierarchy.
- Put each figure at its correct reading position in the LaTeX using the exact marker [[FIGURE:figure_1]] (matching its id).
- For each non-text diagram, photograph, chart, or illustration, provide a tight bounding box in figures. Coordinates are normalized to 0..1 relative to the full page image, origin at top-left. Do not classify ordinary text blocks or mathematical equations as figures.
- If there are no figures, return an empty figures array.
- Mark genuinely unreadable text as \text{{[unclear]}}. Never silently omit a readable paragraph.
- Do not return a LaTeX preamble, document environment, markdown fences, or commentary.
- JSON strings must be correctly escaped.
"""
    response = requests.post(
        endpoint,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "temperature": 0,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
                ],
            }],
        },
        timeout=(20, 300),
    )
    if not response.ok:
        raise RuntimeError(f"AI API 第 {page['number']} 页请求失败（HTTP {response.status_code}）：{response.text[:1200]}")
    payload = response.json()
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"AI API 返回格式不符合 Chat Completions 规范：{payload}") from exc
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    parsed = _parse_vision_response(str(content))
    fragment = _clean_latex_fragment(str(parsed.get("latex", "")))

    assets: dict[str, bytes] = {}
    image = Image.open(io.BytesIO(page["image"])).convert("RGB")
    for item in parsed.get("figures", []):
        if not isinstance(item, dict):
            continue
        figure_id = str(item.get("id", ""))
        bbox = item.get("bbox")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", figure_id) or not isinstance(bbox, list) or len(bbox) != 4:
            continue
        try:
            x0, y0, x1, y1 = [float(v) for v in bbox]
        except (TypeError, ValueError):
            continue
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            continue
        # A small padding prevents strokes and labels at figure edges from being clipped.
        pad_x, pad_y = 0.008, 0.008
        left = max(0, int((x0 - pad_x) * image.width))
        top = max(0, int((y0 - pad_y) * image.height))
        right = min(image.width, int((x1 + pad_x) * image.width))
        bottom = min(image.height, int((y1 + pad_y) * image.height))
        crop = image.crop((left, top, right, bottom))
        filename = f"p{page['number']:04d}_{figure_id}.jpg"
        out = io.BytesIO()
        crop.save(out, format="JPEG", quality=94, optimize=True)
        assets[filename] = out.getvalue()
        marker = f"[[FIGURE:{figure_id}]]"
        include = (
            "\\begin{center}\n"
            f"\\includegraphics[width=0.96\\linewidth,height=0.38\\textheight,keepaspectratio]{{{filename}}}\n"
            "\\end{center}"
        )
        if marker in fragment:
            fragment = fragment.replace(marker, include, 1)
        else:
            # Preserve the detected figure even if the model omitted its marker.
            fragment += "\n\n" + include
    # Remove markers for any figures whose crop was invalid.
    fragment = re.sub(r"\[\[FIGURE:[A-Za-z0-9_-]+\]\]", "", fragment)
    return fragment, assets


def _latex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%",
        "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
        "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in text)


def _local_ocr(page: dict, language: str) -> str:
    if page["text"]:
        text = page["text"]
    else:
        try:
            import pytesseract
            text = pytesseract.image_to_string(
                Image.open(io.BytesIO(page["image"])), lang=language, config="--psm 3"
            )
        except ImportError as exc:
            raise RuntimeError("本地 OCR 需要安装 pytesseract，并在系统中安装 Tesseract OCR。") from exc
        except Exception as exc:
            raise RuntimeError(f"第 {page['number']} 页本地 OCR 失败：{exc}") from exc
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if not paragraphs:
        paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n\n".join(_latex_escape(p.replace("\n", " ")) for p in paragraphs)


def process_pages(
    pages: list[dict],
    mode: str,
    api_base: str = "",
    api_key: str = "",
    model: str = "",
    language: str = "chi_sim+eng",
    progress_callback: Callable[[int, int], None] | None = None,
) -> tuple[list[str], dict[str, bytes]]:
    if mode == "ai" and (not api_base.strip() or not api_key.strip() or not model.strip()):
        raise ValueError("AI 模式需要填写 API Base URL、API Key 和模型名称。")
    fragments: list[str] = []
    assets: dict[str, bytes] = {}
    for index, page in enumerate(pages, start=1):
        if mode == "ai":
            fragment, page_assets = _call_vision_model(page, api_base, api_key, model)
            assets.update(page_assets)
        elif mode == "local":
            fragment = _local_ocr(page, language)
        else:
            raise ValueError(f"未知识别模式：{mode}")
        fragments.append(fragment or r"\textit{[No readable content detected on this page.]}")
        if progress_callback:
            progress_callback(index, len(pages))
    return fragments, assets


def build_tex_document(
    fragments: list[str],
    paper_width_mm: int = 90,
    paper_height_mm: int = 135,
    font_size_pt: float = 9.5,
    margin_mm: int = 7,
) -> str:
    # Original PDF pages are OCR batches, not output pages: let LaTeX reflow continuously.
    body = "\n\n".join(fragments)
    return rf"""\documentclass[10pt,UTF8,oneside]{{ctexart}}
\usepackage[paperwidth={paper_width_mm}mm,paperheight={paper_height_mm}mm,
left={margin_mm}mm,right={margin_mm}mm,top=9mm,bottom=8mm,headheight=3mm,headsep=3mm]{{geometry}}
\usepackage{{amsmath,amssymb,mathtools,graphicx,booktabs,array,longtable,microtype,enumitem,fancyhdr,hyperref,fontspec}}
\usepackage{{xeCJK}}
\IfFontExistsTF{{Songti SC}}{{\setCJKmainfont[AutoFakeBold=2.2]{{Songti SC}}}}{{\IfFontExistsTF{{STSong}}{{\setCJKmainfont[AutoFakeBold=2.2]{{STSong}}}}{{}}}}
\hypersetup{{hidelinks}}
\\AtBeginDocument{{\\fontsize{{{font_size_pt}pt}}{{{font_size_pt * 1.22:.2f}pt}}\\selectfont}}
\setlength{{\parindent}}{{2em}}
\setlength{{\parskip}}{{0.32em}}
\linespread{{1.22}}
\emergencystretch=1.5em
\setlist{{nosep,leftmargin=1.5em}}
\ctexset{{
  section={{format=\zihao{{-4}}\bfseries\songti,beforeskip=0.55em,afterskip=0.35em}},
  subsection={{format=\zihao{{-4}}\bfseries\songti,beforeskip=0.45em,afterskip=0.25em}}
}}
\pagestyle{{fancy}}
\fancyhf{{}}
\renewcommand{{\headrulewidth}}{{0.35pt}}
\renewcommand{{\footrulewidth}}{{0pt}}
\fancyfoot[C]{{\fontsize{{6.5}}{{7}}\selectfont\thepage}}
\begin{{document}}
\songti
{body}
\end{{document}}
"""


def compile_tex(tex_source: str, assets: dict[str, bytes] | None = None) -> tuple[bytes, str]:
    # Reject common file-I/O and engine escape primitives in AI-generated TeX.
    dangerous = re.search(
        r"\\(?:input|include|openin|openout|read|write|write18|immediate|catcode|csname|directlua|luaexec)\b",
        tex_source,
        flags=re.IGNORECASE,
    )
    if dangerous:
        raise ValueError(f"检测到不允许的 LaTeX 命令：{dangerous.group(0)}")

    with tempfile.TemporaryDirectory(prefix="kindle-pdf-transfer-") as tmp:
        work = Path(tmp)
        (work / "book.tex").write_text(tex_source, encoding="utf-8")
        for filename, data in (assets or {}).items():
            if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", filename):
                raise ValueError(f"不安全的插图文件名：{filename}")
            (work / filename).write_bytes(data)
        command = [
            "xelatex", "-no-shell-escape", "-interaction=nonstopmode",
            "-halt-on-error", "-file-line-error", "book.tex",
        ]
        logs = []
        for _ in range(2):
            result = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=240)
            logs.append(result.stdout + "\n" + result.stderr)
            if result.returncode != 0:
                raise RuntimeError("XeLaTeX 编译失败。请检查字体、宏包或 LaTeX 错误。\n" + logs[-1][-8000:])
        pdf_path = work / "book.pdf"
        if not pdf_path.exists():
            raise RuntimeError("XeLaTeX 未生成 PDF 文件。\n" + logs[-1][-4000:])
        return pdf_path.read_bytes(), "\n".join(logs)
