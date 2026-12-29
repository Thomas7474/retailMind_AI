
FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies
COPY backend/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --default-timeout=300 -r requirements.txt

# Copy backend and ML files
COPY backend ./backend
COPY ml ./ml

# Create upload directory
RUN mkdir -p backend/uploads

EXPOSE 5000

CMD ["python", "backend/app.py"]
