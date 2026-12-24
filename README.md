# Kindle PDF Transfer

将普通 PDF、扫描版 PDF 转换为可编辑 LaTeX，再重排为适合 6 英寸 Kindle 阅读的 PDF。应用在本机运行，支持 Safari。

**工作流：** PDF 上传 → OCR / 数学公式识别 → LaTeX 内容重建 → 人工校对 → XeLaTeX 编译 → Kindle PDF。

## 当前功能

- **AI 视觉 OCR**：通过 OpenAI-compatible Chat Completions API 逐页识别中文、英文、数学公式、标题、列表和表格。
- **传统本地 OCR**：优先读取 PDF 内嵌文本；扫描页可使用 Tesseract OCR。普通文本效果较好，数学公式识别能力有限。
- **LaTeX 中间稿**：识别后可在网页中编辑完整 LaTeX，再编译 PDF。
- **插图保留**：视觉模型返回图像区域坐标后，程序从原始页面渲染图中裁切插图，并在 LaTeX 对应位置插入。复杂图文混排仍需人工检查。
- **Kindle 页面**：默认 90 × 135 mm，可在界面调整；默认 9.5 pt 宋体风格、段落缩进、连续重排、页眉细线和小页码。

## 本地模型开发

本项目正在分阶段建立不依赖 Ollama 和云端 API 的本地识别系统。

Phase 01 引入两个独立的开源模型：

- **Surya 2.5**：整页 OCR、版面结构、阅读顺序和表格识别。
- **UniMERNet Small**：数学公式图片转 LaTeX。

模型权重首次下载后保存在本地；完成缓存后可以离线推理。模型代码、权重和数据集许可证需分别遵守，权重不提交到 Git。

请阅读：[Phase 01 本地模型安装与验证指南](docs/LOCAL_MODEL_PHASE_01.md)。

**当前阶段边界：** Phase 01 只负责模型环境建立和独立推理验证，尚未替换 Streamlit 主程序中的 OCR 流程，也尚未把 Surya 公式区域自动传给 UniMERNet。完成目标 Mac 上的运行验证后，再进入 Phase 02 集成。

## 系统要求

- macOS Apple Silicon；当前开发目标为 M4 / 32GB 统一内存。
- 主应用使用 Python 3.11 或更新版本。
- 本地模型使用独立 Python 3.11 环境，避免依赖冲突。
- XeLaTeX 用于生成 PDF。
- Homebrew、Git 用于安装本地模型依赖。

如果尚未安装 MacTeX：

```bash
brew install --cask mactex-no-gui
```

如果使用 MacTeX Basic，缺少中文宏包时执行：

```bash
sudo tlmgr install ctex fandol
```

检查 TeX：

```bash
export PATH="/Library/TeX/texbin:$PATH"
xelatex --version
```

## 安装与运行主应用

```bash
git clone https://github.com/Curiosorium/kindle-pdf-transfer.git
cd kindle-pdf-transfer
bash run.sh
```

在 Safari 打开 Streamlit 显示的本地地址，通常为 `http://localhost:8501`。

## 现有识别模式

### API 视觉 OCR

在侧边栏填写 API Base URL、API Key 和支持图像输入的模型 ID。页面图像会发送到所配置的服务商，服务商可能按用量收费。

### 传统本地 OCR

选择本地 OCR。扫描页需要 Tesseract 及对应语言包。此模式适合普通文本，但无法可靠恢复复杂数学公式、矩阵和页面结构。

## Kindle 页面排版

默认输出尺寸为 90 × 135 mm，作为 6 英寸屏幕的起始页面规格，可在界面调整。

- 中文正文优先使用宋体。
- 正文默认 9.5 pt。
- 原 PDF 页仅作为处理单位，不强制在输出中逐页换页。
- 公式使用 LaTeX 数学环境。
- 识别路径提供图像坐标时，插图按识别区域裁切并保留。

## 质量边界

OCR 不是无损转换。负号、上下标、矩阵、公式编号、脚注和图注都可能被误识别。请在下载最终 PDF 前检查可编辑的 LaTeX 中间稿。

## 测试

```bash
python -m unittest discover -s tests -v
```

## 许可证

请参阅 [LICENSE](LICENSE)。
