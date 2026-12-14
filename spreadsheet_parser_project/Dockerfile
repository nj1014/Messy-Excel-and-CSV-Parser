FROM python:3.14.11-trixie

WORKDIR /app

RUN pip install --no-cache-dir fastapi uvicorn
# Copy application code
COPY . .

ENV PYTHONUNBUFFERED=1
ENV PORT=8080

CMD ["uvicorn", "rest_api:api", "--host", "0.0.0.0", "--port", "8080"]