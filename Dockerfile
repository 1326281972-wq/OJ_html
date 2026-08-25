FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    CXX=g++

WORKDIR /app

# 一次性装好 g++ 工具链（评审冷启动用）
RUN apt-get update -y \
    && apt-get install -y --no-install-recommends gcc g++ make \
    && rm -rf /var/lib/apt/lists/*

# 先装依赖（利用 Docker layer 缓存）
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --upgrade pip \
    && pip install -r backend/requirements.txt

# 再拷源码（变动大放后面）
COPY backend ./backend
COPY judge ./judge
COPY index.html ./
COPY render-start.sh ./render-start.sh
RUN chmod +x ./render-start.sh

EXPOSE 8000

# 健康检查（Render web service 用）
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import urllib.request,sys; \
sys.exit(0) if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health',timeout=3).status==200 else sys.exit(1)"

CMD ["bash", "./render-start.sh"]
