FROM python:3.11-slim

WORKDIR /app

COPY requirements-prod.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app
ENV PORT=8050
EXPOSE 8050

CMD gunicorn app.main:server --bind 0.0.0.0:${PORT} --workers 2 --timeout 120
