FROM python:3.11-slim

WORKDIR /app

COPY . .
COPY kubectl /usr/local/bin/kubectl
COPY helm /usr/local/bin/helm

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8000

ENTRYPOINT ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
