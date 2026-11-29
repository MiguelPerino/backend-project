FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app.py backend/config.py backend/database.py ./
COPY backend/controllers/ controllers/
COPY backend/models/ models/
COPY backend/views/ views/
COPY frontend/ /frontend/

CMD ["python", "app.py"]
