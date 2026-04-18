FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir .

COPY src/ src/

EXPOSE 8000

CMD ["uvicorn", "src.agent_v1.main:app", "--host", "0.0.0.0", "--port", "8000"]
