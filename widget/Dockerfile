# Бэкенд консультанта (виджет): FastAPI + RAG + локальная LLM (OpenAI-совместимая).
# Отдельный модуль — не связан с api/ (приём заявок).
# Строка подключения к LLM и модель — через переменные окружения из compose
# (LLM_BASE_URL, LLM_MODEL, LLM_API_KEY — см. compose.yaml и compose.env.example);
# в образ секреты не запекаются.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Прочность pip на нестабильной сети (переопределять: docker build
# --build-arg PIP_RETRIES=15 --build-arg PIP_TIMEOUT=90). Версии при этом
# не меняются — зафиксированы в requirements.txt.
# Если pypi.org недоступен — свой индекс:
#   docker compose build --build-arg PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple widget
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
COPY knowledge ./knowledge

RUN chown -R appuser:appgroup /app

USER appuser
EXPOSE 8100

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8100"]
