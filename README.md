# Kindle PDF Transfer

将普通 PDF、扫描版 PDF 转换为可编辑 LaTeX，再重排为适合 6 英寸 Kindle 阅读的 PDF。应用在本机运行，支持 Safari。

**工作流：** PDF 上传 → 逐页视觉 OCR → LaTeX 内容重建 → 人工校对 → XeLaTeX 编译 → Kindle PDF。

## 当前功能

- **AI 视觉 OCR**：通过 OpenAI-compatible Chat Completions API 逐页识别中文、英文、数学公式、标题、列表和表格。
- **API 配置界面**：填写 API Base URL、API Key、Vision Model；密钥只在当前 Streamlit 会话内使用，不写入仓库。
- **本地模式**：优先读取 PDF 内嵌文本；扫描页可使用 Tesseract OCR。普通文本效果较好，数学公式识别能力有限。
- **LaTeX 中间稿**：识别后可在网页中编辑完整 LaTeX，再编译 PDF。
- **插图保留**：AI 识别模式要求模型返回图像区域坐标，程序从原始页面渲染图中裁切插图，并在 LaTeX 对应位置插入。复杂图文混排仍需人工检查。
- **Kindle 页面**：默认 90 × 135 mm，可在界面调整；默认 9.5 pt 宋体风格、段落缩进、连续重排、页眉细线和小页码。
- **自动化测试**：GitHub Actions 运行 Python 单元测试。

## 系统要求

- macOS，Python 3.11 或更新版本。
- XeLaTeX。推荐 MacTeX；确保终端能运行 `xelatex`。
- 本地 OCR 模式需要 Tesseract 及对应语言包。

如果尚未安装 MacTeX：

```bash
brew install --cask mactex-no-gui
```

如果使用 MacTeX Basic，项目启动脚本会检查并尝试安装中文排版所需的 `ctex` 与 `fandol` 包。也可以手动执行：

```bash
sudo tlmgr install ctex fandol
```

如果已经安装 MacTeX，无需重复安装。检查 TeX 路径：

```bash
export PATH="/Library/TeX/texbin:$PATH"
xelatex --version
```

## 安装与运行

首次安装：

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

`run.sh` 会检查 XeLaTeX 和中文宏包、建立 Python 虚拟环境、安装依赖并启动界面。在 Safari 打开 Streamlit 输出的本地地址，通常为 `http://localhost:8501`。

## AI OCR 配置

在侧边栏选择 **AI 视觉模型**：

- **API Base URL**：例如 `https://api.openai.com/v1`，或你的服务商提供的兼容接口地址。
- **API Key**：服务商密钥。
- **Vision Model**：支持图像输入、并兼容 OpenAI Chat Completions 图片消息格式的模型 ID。

程序将每一页渲染为高分辨率图像并单独发送。AI 返回结构化 LaTeX 内容和插图边界框。服务商可能按用量收费，页面图像会发送到你配置的服务商；请勿上传不适合外传的文件。

## 本地 OCR 配置

选择 **本地 OCR**。默认语言为简体中文与英文 `chi_sim+eng`。可以在界面切换语言。

本地模式适合文字层完整的 PDF 和普通扫描文字。它无法可靠恢复复杂公式、矩阵、表格结构或图文布局。数学教材建议使用 AI 视觉 OCR。

## 版式设计

输出尺寸默认是 90 × 135 mm，作为 6 英寸屏幕的起始页面规格。不同 Kindle 型号的显示区域略有差异，可在界面调整。

排版遵循：
- 中文正文使用宋体优先，缺少指定字体时沿用 ctex 字体回退。
- 正文默认 9.5 pt，段落缩进，适度行距。
- 原 PDF 页只作为 OCR 分批单位，不强制在输出中逐页换页；文字会连续流动重排。
- 公式使用 LaTeX 数学环境；插图按识别区域裁切并保留。
- 页眉细线、页码缩小，减少装饰性留白。

## 质量边界

OCR 不是无损转换。模型可能误认负号、上下标、矩阵、公式编号、脚注或图注。复杂插图可能出现裁切偏差。程序保留 LaTeX 中间稿，方便在最终编译前逐项校对。

目前版本以可读、可重排的正文和数学内容为目标，不保证与原 PDF 像素级一致。AI 生成的 LaTeX 会在编译前进行基本危险命令检查，并关闭 shell escape；仍应检查生成内容。

## 常见问题

- **找不到 `xelatex`**：确认 `/Library/TeX/texbin` 在 PATH 中，然后重新打开终端。
- **找不到 `ctexart.cls`**：使用 MacTeX 或通过 TeX Live Manager 安装 `ctex`。
- **Tesseract 缺少语言**：运行 `tesseract --list-langs` 并安装对应语言包。
- **AI 接口报错**：确认模型支持图像输入，且服务商兼容 `/chat/completions` 图片消息格式。
- **PDF 编译失败**：展开编译日志，根据报错修正网页中的 LaTeX 源码。

## 测试

```bash
python -m unittest discover -s tests -v
```

MIT License.
