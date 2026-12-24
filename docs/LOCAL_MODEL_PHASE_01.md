# Phase 01：本地 OCR 模型部署与验证

目标设备：Apple Silicon Mac M4，32GB 统一内存。

本阶段部署两个独立的开源模型：

- **Surya 2.5**：整页 OCR、版面分析、阅读顺序和表格识别。
- **UniMERNet Small**：数学公式图片转 LaTeX。

不需要 Ollama、云端 API、API Key 或付费推理服务。

## 为什么使用两个环境？

Surya 与 UniMERNet 的依赖栈不同，必须隔离安装，避免影响 Streamlit 主应用：

- `.venvs/surya`：Surya 2.5 客户端与命令行工具。
- `.venvs/unimernet`：UniMERNet 官方代码与 PyTorch 公式识别。
- `third_party/UniMERNet`：上游代码仓库。
- `models_local/unimernet_small`：下载的模型权重，不提交到 Git。

Surya 2.5 在 Apple Silicon 上支持 llama.cpp，并提供实验性的 MLX 后端。本阶段先采用上游文档明确记录的 llama.cpp 路线；MLX 留待基准运行成功后再单独比较。

## 安装

在项目根目录运行：

```bash
bash scripts/setup_local_models.sh
```

脚本会在下载前询问确认，然后安装 Homebrew `llama.cpp`、克隆 UniMERNet 源码、下载 Small 权重并建立独立环境。

模型环境使用 Python 3.11。如果系统中没有 `python3.11`，请先安装 Python 3.11，或通过 `PYTHON_BIN` 指定其可执行文件：

```bash
PYTHON_BIN=/absolute/path/to/python3.11 bash scripts/setup_local_models.sh
```

Surya 权重会在第一次推理时由上游工具下载。首次运行需要联网；权重和依赖缓存完成后，推理可以离线运行。

## 环境检查

```bash
.venvs/surya/bin/python scripts/check_local_models.py
```

检查脚本会报告架构、Surya CLI、llama.cpp、UniMERNet 源码、权重文件和 UniMERNet 环境中的 MPS 状态。它不会下载权重、启动推理服务或修改文件。

## Surya 单页测试

准备一张 PNG 或 JPEG 页面图像：

```bash
.venvs/surya/bin/python scripts/run_surya_page.py \
  /absolute/path/to/page.png \
  --output ./artifacts/surya_page.json
```

脚本使用 Surya 官方文档中的 `surya_ocr INPUT --stdout` 接口，并将结构化 JSON 保存到指定位置。第一次推理会下载权重并启动本地 llama.cpp 后端。

## UniMERNet 公式批量测试

UniMERNet 适配器遵循上游 `demo.py` 的模型加载方式，并在 Apple Silicon 上优先选择 MPS；不可用时回退 CPU。

将公式图片放入一个目录，然后执行：

```bash
.venvs/unimernet/bin/python scripts/unimernet_batch.py \
  --input-dir /absolute/path/to/formula_crops \
  --output ./artifacts/unimernet_predictions.json
```

适配器默认寻找：

`models_local/unimernet_small/unimernet_small.pth`

运行前请确认下载的模型仓库确实包含此文件。

## 兼容性说明

UniMERNet 上游 demo 配置默认使用 CUDA。适配器会在 MPS 可用时选择 MPS，并关闭分布式执行。这是针对本项目的适配，不能据此断言 UniMERNet 的所有算子都支持 MPS。如果运行时遇到不支持的算子，请保留完整错误信息，并先尝试 CPU 回退，不要直接修改模型权重或训练代码。

Surya 的 MLX 后端仍是实验性选项，因此不作为第一轮默认方案。

## 本阶段尚未实现的内容

- 尚未把 Surya 的公式区域自动裁切并传递给 UniMERNet。
- 尚未替换 Streamlit 主程序的现有 OCR 流程。
- 尚未对任何模型进行微调。
- 尚未在目标 Mac 上完成运行时间、内存峰值和识别准确率测试。

这些属于后续 Phase 02–05。请勿将模型权重、原始教材 PDF 或个人训练数据提交到 Git。
