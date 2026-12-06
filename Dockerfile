FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .

RUN useradd --create-home --uid 1000 quizcord \
    && mkdir -p /app/data \
    && chown quizcord:quizcord /app/data
USER quizcord

CMD ["python", "-m", "quizcord"]
