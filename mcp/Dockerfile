# MCP-адаптер (модуль mcp/): FastMCP (streamable HTTP @ /mcp) → REST api/.
# Отдельный модуль — не связан с api/ (основной бэкенд — единственный
# владелец валидации и БД). Строка подключения к api/ — через переменную
# окружения API_BASE_URL из compose; секретов в модуле нет.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Прочность pip на нестабильной сети (переопределять: docker build
# --build-arg PIP_RETRIES=15 --build-arg PIP_TIMEOUT=90). Версии при этом
# не меняются — зафиксированы в requirements.txt.
# Если pypi.org недоступен — свой индекс:
#   docker compose build --build-arg PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple mcp
ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_RETRIES=10
ARG PIP_TIMEOUT=60
ENV PIP_INDEX_URL=$PIP_INDEX_URL \
    PIP_RETRIES=$PIP_RETRIES \
    PIP_TIMEOUT=$PIP_TIMEOUT

WORKDIR /app

RUN addgroup --gid 1000 appgroup \
    && adduser --uid 1000 --ingroup appgroup --home /app appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

RUN chown -R appuser:appgroup /app

USER appuser
EXPOSE 8200

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8200"]
