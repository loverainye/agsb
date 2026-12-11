# Enzonic Deploy detects this Dockerfile as a server deployment and forwards
# its injected PORT to the container.
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# Install the same runtime dependencies used by the Streamlit bootstrap.  In
# particular, cryptography is needed to restore an encrypted Tailscale state.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件到容器
COPY . .

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# The hosting platform's PORT is owned by the Enzonic routing proxy.  The
# launcher uses SINGBOX_PORT (default 49999) for the local proxy listener.
COPY enzonic-entrypoint.sh ./
RUN chmod 755 ./enzonic-entrypoint.sh

CMD ["./enzonic-entrypoint.sh"]
