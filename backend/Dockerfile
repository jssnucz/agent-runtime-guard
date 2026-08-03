# Agent Runtime Guard - 后端 API（FastAPI + uvicorn）
# 构建：
#   docker build -t arg-backend ./backend

FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts

# 默认 Mock LLM（无外部 key 即可体验全链路）；接入真实模型时通过环境变量覆盖
ENV MOCK_LLM=1

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
