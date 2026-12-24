#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v xelatex >/dev/null 2>&1; then
  echo "未找到 XeLaTeX。请先安装 MacTeX，或将 /Library/TeX/texbin 加入 PATH。"
  exit 1
fi

if ! kpsewhich ctexart.cls >/dev/null 2>&1; then
  echo "未找到 ctexart.cls。正在安装中文排版所需的 ctex 与 Fandol 字体包……"
  if [ -x /Library/TeX/texbin/tlmgr ]; then
    TLMGR=/Library/TeX/texbin/tlmgr
  elif command -v tlmgr >/dev/null 2>&1; then
    TLMGR="$(command -v tlmgr)"
  else
    echo "未找到 tlmgr。请安装完整 MacTeX，或安装 TeX Live 的 ctex 与 fandol 包。"
    exit 1
  fi

  if [ "$(id -u)" -eq 0 ]; then
    "$TLMGR" install ctex fandol
  else
    sudo "$TLMGR" install ctex fandol
  fi
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo "启动 Kindle PDF Transfer；请在 Safari 打开 Streamlit 显示的本地地址。"
exec streamlit run app.py
