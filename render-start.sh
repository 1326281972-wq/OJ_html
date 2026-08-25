#!/usr/bin/env bash
# Render 启动脚本：seed 数据 -> 后台起评测 daemon -> 起后端
# 免费实例每次休眠唤醒都会重建容器，因此 seed 每次执行（脚本幂等）。
set -e

PORT="${PORT:-8000}"
export OJ_BASE_URL="http://localhost:${PORT}"

cd backend
echo "[start] seeding database (idempotent)..."
python -m scripts.seed

echo "[start] starting judge daemon (CXX=${CXX:-g++})..."
nohup python ../judge/judge_daemon.py > ../judge-run.log 2>&1 &

echo "[start] starting uvicorn on :${PORT}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
