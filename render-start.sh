#!/usr/bin/env bash
# Render 启动脚本：seed 数据 -> 起后端 -> 探活 -> 起评测 daemon -> 保持容器存活
# 免费实例每次休眠唤醒都会重建容器，因此 seed 每次执行（脚本幂等）。
set -e

PORT="${PORT:-8000}"
export OJ_BASE_URL="http://localhost:${PORT}"

cd backend
echo "[start] seeding database (idempotent)..."
python -m scripts.seed

echo "[start] starting uvicorn on :${PORT}..."
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" > ../backend-run.log 2>&1 &

echo "[start] waiting for API health..."
for i in $(seq 1 30); do
  if python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:${PORT}/api/v1/health', timeout=2).status==200 else 1)" 2>/dev/null; then
    echo "[start] API is up (${i}s)"
    break
  fi
  sleep 1
done

echo "[start] starting judge daemon (CXX=${CXX:-g++})..."
nohup python ../judge/judge_daemon.py > ../judge-run.log 2>&1 &

echo "[start] all services started, keeping alive..."
tail -f /dev/null
