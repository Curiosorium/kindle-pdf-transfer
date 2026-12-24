from __future__ import annotations
import base64
import io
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


def extract_pdf_pages(data: bytes, dpi: int = 180) -> list[dict]:
    doc = fitz.open(stream=data, filetype="pdf")
    pages = []
    matrix = fitz.Matrix(dpi / 72, dpi / 72)
    for index, page in enumerate(doc):
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=88, optimize=True)
        pages.append({"number": index + 1, "image": buffer.getvalue(), "text": page.get_text("text").strip()})
    return pages


def _clean_latex_fragment(content: str) -> str:
    content = re.sub(r"^\s*\x60\x60\x60(?:latex|tex)?\s*", "", content, flags=re.I)
    content = re.sub(r"\s*\x60\x60\x60\s*$", "", content)
    content = re.sub(r"\\documentclass(?:\[[^]]*\])?\{[^}]*\}", "", content)
    content = re.sub(r"\\usepackage(?:\[[^]]*\])?\{[^}]*\}", "", content)
    content = content.replace("\\begin{document}", "").replace("\\end{document}", "")
    return content.strip()


def _call_vision_model(image_bytes: bytes, page_number: int, api_base: str, api_key: str, model: str) -> str:
    endpoint = api_base.rstrip("/") + "/chat/completions"
    image_url = "data:image/jpeg;base64," + base64.b64encode(image_bytes).decode("ascii")
    prompt = (
        f"This is page {page_number} of a book. Transcribe all readable content into a LaTeX body fragment. "
        "Preserve the original language, paragraph order, headings, lists, mathematical notation, equation "
        "numbering, tables and captions. Use standard LaTeX math delimiters and environments. "
        "Do not invent missing or illegible content; mark uncertain text as \\text{[unclear]}. "
        "Do not include a preamble, \\begin{document}, or \\end{document}. "
        "Do not summarize, translate, or explain. Return only the LaTeX fragment."
    )
    response = requests.post(
        endpoint,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}},
        ]}]},
        timeout=(20, 240),
    )
    if not response.ok:
        raise RuntimeError(f"AI API 第 {page_number} 页请求失败（HTTP {response.status_code}）：{response.text[:1200]}")
    payload = response.json()
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"AI API 返回格式不符合 Chat Completions 规范：{payload}") from exc
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return _clean_latex_fragment(str(content))


def _latex_escape(text: str) -> str:
    replacements = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
                    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
                    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(replacements.get(char, char) for char in text)


def _local_ocr(page: dict, language: str) -> str:
    if page["text"]:
        text = page["text"]
    else:
        try:
            import pytesseract
            text = pytesseract.image_to_string(Image.open(io.BytesIO(page["image"])), lang=language, config="--psm 3")
        except ImportError as exc:
            raise RuntimeError("本地 OCR 需要安装 pytesseract，并在系统中安装 Tesseract OCR。请查看 README。") from exc
        except Exception as exc:
            raise RuntimeError(f"第 {page['number']} 页本地 OCR 失败：{exc}") from exc
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if not paragraphs:
        paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n\n".join(_latex_escape(p.replace("\n", " ")) for p in paragraphs)


def process_pages(pages: list[dict], mode: str, api_base: str = "", api_key: str = "",
                  model: str = "", language: str = "chi_sim+eng",
                  progress_callback: Callable[[int, int], None] | None = None) -> list[str]:
    if mode == "ai" and (not api_base.strip() or not api_key.strip() or not model.strip()):
        raise ValueError("AI 模式需要填写 API Base URL、API Key 和模型名称。")
    fragments = []
    for index, page in enumerate(pages, start=1):
        if mode == "ai":
            fragment = _call_vision_model(page["image"], page["number"], api_base, api_key, model)
        elif mode == "local":
            fragment = _local_ocr(page, language)
        else:
            raise ValueError(f"未知识别模式：{mode}")
        fragments.append(fragment or r"\textit{[No readable content detected on this page.]}")
        if progress_callback:
            progress_callback(index, len(pages))
    return fragments


def build_tex_document(fragments: list[str], paper_width_mm: int = 90, paper_height_mm: int = 120,
                       font_size_pt: float = 9.0, margin_mm: int = 7) -> str:
    body = "\n\n\\clearpage\n\n".join(fragments)
    return rf"""\documentclass[{font_size_pt}pt,UTF8,oneside]{{ctexart}}
\usepackage[paperwidth={paper_width_mm}mm,paperheight={paper_height_mm}mm,
left={margin_mm}mm,right={margin_mm}mm,top={margin_mm}mm,bottom={margin_mm}mm]{{geometry}}
\usepackage{{amsmath,amssymb,mathtools,graphicx,booktabs,array,longtable,microtype,enumitem,fancyhdr,hyperref}}
\hypersetup{{hidelinks}}
\setlength{{\parindent}}{{1em}}
\setlength{{\parskip}}{{0.35em}}
\linespread{{1.12}}
\setlist{{nosep,leftmargin=1.5em}}
\pagestyle{{plain}}
\begin{{document}}
{body}
\end{{document}}
"""


def compile_tex(tex_source: str) -> tuple[bytes, str]:
    # AI-generated TeX is untrusted input. Disable shell escape and reject file I/O
    # or engine-level commands that could read or write outside the temporary build.
    dangerous = re.search(
        r"\\\\(?:input|include|openin|openout|read|write|write18|immediate|catcode|csname|directlua|luaexec)\\b",
        tex_source,
        flags=re.IGNORECASE,
    )
    if dangerous:
        raise ValueError(f"检测到不允许的 LaTeX 命令：{dangerous.group(0)}")

    with tempfile.TemporaryDirectory(prefix="kindle-pdf-transfer-") as tmp:
        work = Path(tmp)
        (work / "book.tex").write_text(tex_source, encoding="utf-8")
        command = ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", "book.tex"]
        logs = []
        for _ in range(2):
            result = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=180)
            logs.append(result.stdout + "\n" + result.stderr)
            if result.returncode != 0:
                raise RuntimeError("XeLaTeX 编译失败。请检查缺失宏包或 LaTeX 错误。\n" + logs[-1][-7000:])
        pdf_path = work / "book.pdf"
        if not pdf_path.exists():
            raise RuntimeError("XeLaTeX 未生成 PDF 文件。\n" + logs[-1][-4000:])
        return pdf_path.read_bytes(), "\n".join(logs)
