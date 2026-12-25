#!/usr/bin/env python3
"""Convert Markdown files to Kindle-friendly EPUB using the Pandoc CLI.

Pandoc is an external dependency; this project does not bundle its binary.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def build_command(
    source: Path,
    output: Path,
    *,
    epub_version: str = "3",
    title: str | None = None,
    author: str | None = None,
    language: str = "zh-CN",
    toc_depth: int = 3,
    css: Path | None = None,
) -> list[str]:
    """Build a Pandoc command while keeping relative Markdown assets resolvable."""
    command = [
        "pandoc",
        str(source.resolve()),
        "--from=markdown+tex_math_dollars+raw_tex",
        f"--to=epub{epub_version}",
        "--standalone",
        "--toc",
        f"--toc-depth={toc_depth}",
        f"--metadata=lang:{language}",
        f"--resource-path={source.resolve().parent}",
        "--output",
        str(output.resolve()),
    ]
    if title:
        command.append(f"--metadata=title:{title}")
    if author:
        command.append(f"--metadata=author:{author}")
    if css:
        command.extend(["--css", str(css.resolve())])
    return command


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="将 Markdown 转换为 EPUB 3/EPUB 2，供后续 AZW3/MOBI 转换工具使用。"
    )
    parser.add_argument("input", type=Path, help="输入 Markdown 文件（.md）")
    parser.add_argument("-o", "--output", type=Path, help="输出 EPUB 路径；默认与输入文件同名")
    parser.add_argument("--epub-version", choices=("2", "3"), default="3",
                        help="EPUB 版本，默认 3；若下游工具不兼容可尝试 2")
    parser.add_argument("--title", help="书名；不填写时优先使用 Markdown YAML 元数据")
    parser.add_argument("--author", help="作者；不填写时优先使用 Markdown YAML 元数据")
    parser.add_argument("--language", default="zh-CN", help="语言标签，默认 zh-CN")
    parser.add_argument("--toc-depth", type=int, choices=range(1, 7), default=3,
                        help="目录层级 1–6，默认 3")
    parser.add_argument("--css", type=Path, help="可选 EPUB CSS 文件")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.input.expanduser()
    if not source.is_file():
        print(f"错误：找不到输入文件：{source}", file=sys.stderr)
        return 2
    if source.suffix.lower() not in {".md", ".markdown"}:
        print("错误：输入文件必须是 .md 或 .markdown。", file=sys.stderr)
        return 2
    if args.css and not args.css.expanduser().is_file():
        print(f"错误：找不到 CSS 文件：{args.css}", file=sys.stderr)
        return 2

    pandoc = shutil.which("pandoc")
    if not pandoc:
        print(
            "错误：未检测到 Pandoc。macOS 可运行：brew install pandoc\n"
            "安装说明：https://pandoc.org/installing.html",
            file=sys.stderr,
        )
        return 127

    source = source.resolve()
    output = (args.output.expanduser() if args.output else source.with_suffix(".epub")).resolve()
    if source == output:
        print("错误：输出文件不能覆盖输入 Markdown。", file=sys.stderr)
        return 2
    command = build_command(
        source, output, epub_version=args.epub_version,
        title=args.title, author=args.author, language=args.language,
        toc_depth=args.toc_depth, css=args.css.expanduser() if args.css else None,
    )
    command[0] = pandoc
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        print(f"Pandoc 转换失败（退出码 {exc.returncode}）。", file=sys.stderr)
        return exc.returncode or 1
    if not output.is_file() or output.stat().st_size == 0:
        print("错误：Pandoc 未生成有效的 EPUB 文件。", file=sys.stderr)
        return 1
    print(f"EPUB 已生成：{output}")
    print("下一步：使用你现有的 EPUB → AZW3/MOBI 工具转换。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
