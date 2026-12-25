#!/usr/bin/env python3
"""Render Markdown as a fixed-size 6-inch Kindle PDF with MathJax SVG formulas."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

from bs4 import BeautifulSoup
from weasyprint import HTML


def build_pandoc_command(source: Path, output_html: Path, *, title: str | None = None,
                         language: str = "zh-CN", toc_depth: int = 3) -> list[str]:
    command = [
        "pandoc", str(source.resolve()),
        "--from=markdown+tex_math_dollars+raw_tex+fenced_divs+bracketed_spans",
        "--to=html5", "--standalone", "--mathml", "--toc",
        f"--toc-depth={toc_depth}", f"--metadata=lang:{language}",
        f"--resource-path={source.resolve().parent}",
        "--output", str(output_html.resolve()),
    ]
    if title:
        command.append(f"--metadata=title:{title}")
    return command


def _mathjax_script() -> Path:
    return Path(__file__).resolve().parents[1] / "tools" / "mathml_to_svg.cjs"


def convert_mathml_to_svg(soup: BeautifulSoup, *, node: str = "node",
                          renderer: Path | None = None) -> int:
    math_nodes = soup.find_all("math")
    if not math_nodes:
        return 0
    renderer = renderer or _mathjax_script()
    if not shutil.which(node):
        raise RuntimeError("未找到 Node.js。请安装 Node.js 20 或更高版本。")
    if not renderer.is_file():
        raise RuntimeError("找不到 MathJax SVG 渲染脚本。请先在项目根目录运行 npm install。")
    payload = []
    for element in math_nodes:
        payload.append({
            "mathml": str(element),
            "display": element.get("display", "").lower() == "block",
        })
    completed = subprocess.run(
        [node, str(renderer)], input=json.dumps(payload, ensure_ascii=False),
        text=True, capture_output=True, check=True,
    )
    rendered = json.loads(completed.stdout)
    if len(rendered) != len(math_nodes):
        raise RuntimeError("MathJax 返回的公式数量与输入不一致。")
    for original, svg in zip(math_nodes, rendered):
        fragment = BeautifulSoup(svg, "html.parser")
        replacement = fragment.find("svg")
        if replacement is None:
            raise RuntimeError("MathJax 未能为某个公式生成 SVG。")
        replacement["class"] = (replacement.get("class", []) if isinstance(replacement.get("class"), list)
                                else str(replacement.get("class", "")).split()) + ["mathjax-svg"]
        replacement["role"] = "img"
        original.replace_with(replacement)
    return len(math_nodes)


def render_markdown_to_pdf(source: Path, output: Path, *, page_width_mm: float = 90,
                           page_height_mm: float = 135, margin_x_mm: float = 3.5,
                           margin_y_mm: float = 4.5, font_size_pt: float = 10.5, language: str = "zh-CN",
                           title: str | None = None, toc_depth: int = 3,
                           css_path: Path | None = None) -> tuple[int, int]:
    source = source.expanduser().resolve()
    output = output.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"找不到 Markdown 文件：{source}")
    if source.suffix.lower() not in {".md", ".markdown"}:
        raise ValueError("输入文件必须是 .md 或 .markdown。")
    if source == output:
        raise ValueError("输出 PDF 不能覆盖输入 Markdown。")
    if not 60 <= page_width_mm <= 120 or not 100 <= page_height_mm <= 180:
        raise ValueError("页面尺寸超出允许范围。")
    if not 1 <= margin_x_mm <= 12 or not 1 <= margin_y_mm <= 15:
        raise ValueError("左右边距必须在 1–12 mm 之间，上下边距必须在 1–15 mm 之间。")
    if not 6 <= font_size_pt <= 14:
        raise ValueError("正文字号必须在 6–14 pt 之间。")

    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise RuntimeError("未找到 Pandoc。请先安装：https://pandoc.org/installing.html")
    temp_html = output.with_suffix(".intermediate.html")
    command = build_pandoc_command(source, temp_html, title=title, language=language,
                                   toc_depth=toc_depth)
    command[0] = pandoc
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
        html_text = temp_html.read_text(encoding="utf-8")
        soup = BeautifulSoup(html_text, "html.parser")
        math_count = convert_mathml_to_svg(soup)
        if soup.head is None:
            head = soup.new_tag("head")
            soup.html.insert(0, head)
        style = soup.new_tag("style")
        style.string = f"""
@page {{ size: {page_width_mm}mm {page_height_mm}mm; margin: {margin_y_mm}mm {margin_x_mm}mm; }}
html {{ font-family: 'Songti SC', 'STSong', 'Noto Serif CJK SC', serif; margin: 0 !important; padding: 0 !important; }}
body {{ max-width: none !important; width: auto !important; margin: 0 !important; padding: 0 !important; font-size: {font_size_pt}pt; line-height: 1.35; color: #111; overflow-wrap: anywhere; }}
p {{ margin: 0 0 0.55em; text-align: justify; }}
h1, h2, h3, h4 {{ line-height: 1.2; break-after: avoid; }}
h1 {{ font-size: 1.45em; }} h2 {{ font-size: 1.25em; }} h3 {{ font-size: 1.1em; }}
img {{ max-width: 100%; max-height: 110mm; object-fit: contain; }}
svg.mathjax-svg {{ max-width: 100%; height: auto; vertical-align: middle; }}
blockquote, figure, table, pre {{ break-inside: avoid; }}
table {{ border-collapse: collapse; max-width: 100%; font-size: 0.88em; }}
th, td {{ border: 0.5pt solid #888; padding: 2pt 3pt; }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; font-size: 0.82em; }}
code {{ font-family: 'Menlo', monospace; font-size: 0.88em; }}
a {{ color: #111; text-decoration: none; }}
nav#TOC {{ break-after: page; }}
nav#TOC ul {{ padding-left: 1.1em; }}
hr {{ border: 0; border-top: 0.5pt solid #999; }}
"""
        soup.head.append(style)
        if css_path:
            css = css_path.expanduser().resolve()
            if not css.is_file():
                raise FileNotFoundError(f"找不到 CSS 文件：{css}")
            css_link = soup.new_tag("link", rel="stylesheet", href=css.as_uri())
            soup.head.append(css_link)
        HTML(string=str(soup), base_url=source.parent.as_uri()).write_pdf(str(output))
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError("PDF 引擎没有生成有效文件。")
        return math_count, output.stat().st_size
    finally:
        temp_html.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Markdown → 6-inch Kindle PDF（MathJax SVG）")
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--width-mm", type=float, default=90)
    parser.add_argument("--height-mm", type=float, default=135)
    parser.add_argument("--margin-x-mm", type=float, default=3.5, help="左右页边距，默认 3.5 mm")
    parser.add_argument("--margin-y-mm", type=float, default=4.5, help="上下页边距，默认 4.5 mm")
    parser.add_argument("--font-size", type=float, default=10.5, help="正文字号，默认 10.5 pt")
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--title")
    parser.add_argument("--toc-depth", type=int, choices=range(1, 7), default=3)
    parser.add_argument("--css", type=Path)
    args = parser.parse_args(argv)
    source = args.input.expanduser()
    output = args.output.expanduser() if args.output else source.with_suffix(".kindle-6inch.pdf")
    try:
        math_count, size = render_markdown_to_pdf(
            source, output, page_width_mm=args.width_mm, page_height_mm=args.height_mm,
            margin_x_mm=args.margin_x_mm, margin_y_mm=args.margin_y_mm,
            font_size_pt=args.font_size, language=args.language,
            title=args.title, toc_depth=args.toc_depth, css_path=args.css,
        )
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"转换失败：{exc}", file=sys.stderr)
        return 1
    print(f"PDF 已生成：{output}")
    print(f"已渲染 SVG 数学公式：{math_count}")
    print(f"文件大小：{size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
