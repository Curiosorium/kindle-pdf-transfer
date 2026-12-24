# Kindle PDF Transfer

将普通 PDF、扫描版 PDF 转换为可编辑 LaTeX，再重排为适合 6 英寸 Kindle 阅读的 PDF。应用在本机运行，支持 Safari。

**工作流：** PDF 上传 → 本地视觉 OCR / API OCR → LaTeX 内容重建 → 人工校对 → XeLaTeX 编译 → Kindle PDF。

## 当前功能

- **本地视觉模型（新增）**：通过 Ollama 在 Mac 本机运行支持图片输入的视觉语言模型，不需要 API Key，也不会把页面上传到外部服务。
- **AI 视觉 OCR**：通过 OpenAI-compatible Chat Completions API 逐页识别中文、英文、数学公式、标题、列表和表格。
- **传统本地 OCR**：优先读取 PDF 内嵌文本；扫描页可使用 Tesseract OCR。普通文本效果较好，数学公式识别能力有限。
- **LaTeX 中间稿**：识别后可在网页中编辑完整 LaTeX，再编译 PDF。
- **插图保留**：视觉模型返回图像区域坐标，程序从原始页面渲染图中裁切插图，并在 LaTeX 对应位置插入。复杂图文混排仍需人工检查。
- **Kindle 页面**：默认 90 × 135 mm，可在界面调整；默认 9.5 pt 宋体风格、段落缩进、连续重排、页眉细线和小页码。

## 本地视觉模型（推荐）

本地视觉模型使用 Ollama 的 OpenAI-compatible 接口。推理在你的 Mac 上完成，不需要 API Key。第一次运行需要下载模型权重；之后可以离线使用（模型已下载且 Ollama 正常运行时）。

### 1. 安装 Ollama

官方下载： https://ollama.com/download

### 2. 下载视觉模型

打开 macOS 终端：

```bash
ollama pull qwen2.5vl:3b
```

这是较轻量的起点。如果你的 Mac 统一内存较充足，可以尝试更大的视觉模型，例如：

```bash
ollama pull qwen2.5vl:7b
```

模型选择需要在识别准确率、内存占用和速度之间权衡。不要同时加载多个大模型。

### 3. 启动应用

```bash
git clone https://github.com/Curiosorium/kindle-pdf-transfer.git
cd kindle-pdf-transfer
bash run.sh
```

在 Safari 打开 Streamlit 输出的本地地址，通常为 `http://localhost:8501`。

在侧边栏选择 **本地视觉模型（推荐）**：
- 本地模型地址：保持 `http://localhost:11434/v1`
- 本地视觉模型：填写已下载的模型名称，例如 `qwen2.5vl:3b`
- 不需要填写 API Key

确认 Ollama 正在运行。如果连接失败，先在终端运行：

```bash
ollama list
ollama run qwen2.5vl:3b
```

模型名称必须与 `ollama list` 中显示的名称一致。也可以在界面中把模型改为已下载的其他视觉模型。

## API 视觉模型

在侧边栏选择 **API 视觉模型**，填写服务商提供的 API Base URL、API Key 和支持图片输入的模型 ID。页面图像会发送到你配置的服务商；请勿上传不适合外传的文件。

## 传统本地 OCR

选择 **传统本地 OCR**。默认语言为简体中文与英文 `chi_sim+eng`。适合文字层完整的 PDF 和普通扫描文字。它无法可靠恢复复杂公式、矩阵、表格结构或图文布局。

## 系统要求

- macOS，Python 3.11 或更新版本。
- XeLaTeX。推荐 MacTeX；确保终端能运行 `xelatex`。
- 传统 OCR 扫描页需要 Tesseract 及对应语言包。
- 本地视觉模型需要 Ollama，以及足够的统一内存来加载所选模型。

如果尚未安装 MacTeX：

```bash
brew install --cask mactex-no-gui
```

如果使用 MacTeX Basic，项目启动脚本会检查并尝试安装中文排版所需的 `ctex` 与 `fandol` 包。也可以手动执行：

```bash
sudo tlmgr install ctex fandol
```

检查 TeX 路径：

```bash
export PATH="/Library/TeX/texbin:$PATH"
xelatex --version
```

## 安装与运行

```bash
git clone https://github.com/Curiosorium/kindle-pdf-transfer.git
cd kindle-pdf-transfer
bash run.sh
```

以后更新和启动：

```bash
cd ~/kindle-pdf-transfer
git pull origin main
bash run.sh
```

## 版式设计

输出尺寸默认是 90 × 135 mm，作为 6 英寸屏幕的起始页面规格。不同 Kindle 型号的显示区域略有差异，可在界面调整。

- 中文正文使用宋体优先，缺少指定字体时沿用 ctex 字体回退。
- 正文默认 9.5 pt，段落缩进，适度行距。
- 原 PDF 页只作为 OCR 分批单位，不强制在输出中逐页换页；文字会连续流动重排。
- 公式使用 LaTeX 数学环境；插图按识别区域裁切并保留。
- 页眉细线、页码缩小，减少装饰性留白。

## 质量边界

OCR 不是无损转换。视觉模型可能误认负号、上下标、矩阵、公式编号、脚注或图注。复杂插图可能出现裁切偏差。程序保留 LaTeX 中间稿，方便在最终编译前逐项校对。

目前版本以可读、可重排的正文和数学内容为目标，不保证与原 PDF 像素级一致。AI 生成的 LaTeX 会在编译前进行基本危险命令检查，并关闭 shell escape；仍应检查生成内容。

## 常见问题

- **找不到 `xelatex`**：确认 `/Library/TeX/texbin` 在 PATH 中，然后重新打开终端。
- **找不到 `ctexart.cls`**：使用 MacTeX 或通过 TeX Live Manager 安装 `ctex`。
- **本地视觉模型连接失败**：确认 Ollama 正在运行，检查 `http://localhost:11434` 是否可访问，并用 `ollama list` 检查模型名称。
- **模型不支持图片输入**：选择明确支持 vision/image 的 Ollama 模型。
- **传统 OCR 缺少语言**：运行 `tesseract --list-langs` 并安装对应语言包。
- **PDF 编译失败**：展开编译日志，根据报错修正网页中的 LaTeX 源码。

## 测试

```bash
python -m unittest discover -s tests -v
```

MIT License.
