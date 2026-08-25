#!/usr/bin/env bash
# Render 构建脚本：安装 g++ 编译器 + Python 依赖
set -e

echo "[build] installing g++ toolchain..."
apt-get update -y
apt-get install -y --no-install-recommends gcc g++ make

echo "[build] installing python deps..."
pip install --upgrade pip
pip install -r backend/requirements.txt

echo "[build] done"
