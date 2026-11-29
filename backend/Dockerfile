FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app.py config.py database.py ./
COPY controllers/ controllers/
COPY models/ models/
COPY views/ views/

CMD ["python", "app.py"]
