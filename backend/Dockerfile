FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    git \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 安装 pyncm 依赖（setup.py 导入自身需要先装 pycryptodome）
RUN pip install --no-cache-dir pycryptodome requests

# 安装 pyncm（从 GitHub，PyPI 不可用）
RUN pip install --no-cache-dir --no-build-isolation git+https://github.com/kitUIN/pyncm.git

# 复制代码
COPY . .

# 创建数据目录
RUN mkdir -p /data/cache /data/downloads

# 环境变量
ENV PYTHONUNBUFFERED=1
ENV CONFIG_PATH=/app/config.yaml

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
