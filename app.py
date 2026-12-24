from __future__ import annotations
import os
from pathlib import Path
import streamlit as st
from kindle_transfer import build_tex_document, compile_tex, extract_pdf_pages, process_pages, validate_pdf

st.set_page_config(page_title="Kindle PDF Transfer", page_icon="📖", layout="wide")
st.title("Kindle PDF Transfer")
st.caption("PDF → OCR → editable LaTeX → 6-inch Kindle PDF")

with st.sidebar:
    st.header("识别设置")
    mode = st.radio("识别方式", ["本地视觉模型（推荐）", "API 视觉模型", "传统本地 OCR"])
    st.caption("本地视觉模型通过 Ollama 在本机运行，不需要 API Key；传统 OCR 仅适合普通文字。")

    if mode == "本地视觉模型（推荐）":
        api_base = st.text_input("本地模型地址", value=os.getenv("OLLAMA_OPENAI_BASE_URL", "http://localhost:11434/v1"))
        model = st.text_input("本地视觉模型", value=os.getenv("OLLAMA_VISION_MODEL", "qwen2.5vl:3b"))
        api_key = "ollama"
        st.caption("请先安装并启动 Ollama，再下载支持图片输入的视觉模型。模型名称必须与 ollama list 显示的名称一致。")
        st.code("ollama pull qwen2.5vl:3b", language="bash")
    elif mode == "API 视觉模型":
        api_base = st.text_input("API Base URL", value=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"))
        api_key = st.text_input("API Key", value=os.getenv("OPENAI_API_KEY", ""), type="password")
        model = st.text_input("Vision Model", value=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    else:
        api_base, api_key, model = "", "", ""

    language = st.selectbox("传统 OCR 语言", ["chi_sim+eng", "eng", "chi_tra+eng", "jpn+eng"])
    dpi = st.slider("页面识别清晰度（DPI）", 150, 300, 220, 10)
    st.divider()
    st.header("Kindle 页面")
    paper_width = st.number_input("页面宽度（mm）", 70, 110, 90)
    paper_height = st.number_input("页面高度（mm）", 110, 160, 135)
    font_size = st.slider("正文字号（pt）", 8.0, 11.0, 9.5, 0.5)
    margin = st.slider("页边距（mm）", 4, 12, 7)
    auto_compile = st.checkbox("识别完成后自动编译 PDF", value=True)

uploaded = st.file_uploader("上传 PDF", type=["pdf"])
if uploaded:
    raw = uploaded.getvalue()
    try:
        page_count = validate_pdf(raw)
        st.success(f"已载入：{uploaded.name} · {page_count} 页")
    except Exception as exc:
        st.error(f"无法读取 PDF：{exc}")
        st.stop()
    if page_count > 500:
        st.warning("文件超过 500 页。建议先拆分，以免单次处理耗时过长。")
    if mode == "API 视觉模型" and not api_key.strip():
        st.info("填写 API Key 后即可使用 API 视觉识别。")
    if st.button(
        "开始识别并生成 LaTeX",
        type="primary",
        disabled=(page_count > 500 or (mode == "API 视觉模型" and not api_key.strip())),
    ):
        try:
            with st.spinner("正在读取 PDF 页面…"):
                pages = extract_pdf_pages(raw, dpi=dpi)
            progress = st.progress(0, text="准备识别")
            recognition_mode = "local" if mode == "传统本地 OCR" else "ai"
            fragments, figure_assets = process_pages(
                pages, mode=recognition_mode,
                api_base=api_base, api_key=api_key, model=model, language=language,
                progress_callback=lambda done, total: progress.progress(done / total, text=f"正在识别第 {done}/{total} 页"),
            )
            st.session_state["figure_assets"] = figure_assets
            st.session_state["generated_tex"] = build_tex_document(
                fragments, paper_width_mm=paper_width, paper_height_mm=paper_height,
                font_size_pt=font_size, margin_mm=margin,
            )
            st.session_state["source_name"] = Path(uploaded.name).stem
            if auto_compile:
                with st.spinner("正在自动编译 Kindle PDF…"):
                    pdf_bytes, log = compile_tex(
                        st.session_state["generated_tex"],
                        st.session_state.get("figure_assets", {}),
                    )
                st.session_state["compiled_pdf"] = pdf_bytes
                st.session_state["compile_log"] = log
                st.success("识别与 PDF 编译完成。你可以下载 PDF，也可以先修改 LaTeX 再重新编译。")
            else:
                st.success("识别完成。请检查并编辑下面的 LaTeX，再编译 PDF。")
        except Exception as exc:
            st.error(f"处理失败：{exc}")
            st.exception(exc)

if "generated_tex" in st.session_state:
    st.subheader("LaTeX 源码（可编辑）")
    edited_tex = st.text_area("检查 OCR 结果，修正公式、段落或标题后再编译", value=st.session_state["generated_tex"], height=420, key="tex_editor")
    col1, col2 = st.columns([1, 3])
    with col1:
        compile_clicked = st.button("编译 Kindle PDF", type="primary")
    with col2:
        st.download_button("下载 .tex 源码", data=edited_tex.encode("utf-8"), file_name=f"{st.session_state['source_name']}_kindle.tex", mime="text/x-tex")
    if compile_clicked:
        try:
            with st.spinner("正在调用 XeLaTeX 编译…"):
                pdf_bytes, log = compile_tex(edited_tex, st.session_state.get("figure_assets", {}))
            st.session_state["compiled_pdf"] = pdf_bytes
            st.session_state["compile_log"] = log
            st.success("PDF 编译成功。")
        except Exception as exc:
            st.error(f"编译失败：{exc}")
            st.code(str(exc), language="text")
if "compiled_pdf" in st.session_state:
    st.subheader("生成结果")
    st.download_button("下载 6 英寸 Kindle PDF", data=st.session_state["compiled_pdf"], file_name=f"{st.session_state.get('source_name', 'document')}_kindle_6inch.pdf", mime="application/pdf", type="primary")
    with st.expander("查看编译日志"):
        st.text(st.session_state.get("compile_log", ""))
st.divider()
st.caption("OCR 与版面重建不是无损转换。请重点校对数学公式、上下标、表格、脚注和图注。")
