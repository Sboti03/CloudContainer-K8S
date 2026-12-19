
FROM python:3.12-slim

WORKDIR /app

ARG APP_VERSION=1.0

ENV APP_VERSION=${APP_VERSION}
ENV APP_MODE=server
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app.py server.py load_generator.py ./

EXPOSE 5000

CMD ["python", "app.py"]
