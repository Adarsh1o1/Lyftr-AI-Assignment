FROM python:3.11-slim

WORKDIR /app
COPY app /app/app
RUN pip install fastapi uvicorn

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "critical", "--no-access-log"]


