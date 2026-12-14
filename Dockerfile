FROM python:3.12-slim

WORKDIR /app

# Install dependencies first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project source
COPY . .

# Seed initial 6-month demo DB & train ML model inside image
RUN python scripts/seed_data.py --reset && python ml/train_lead_scorer.py

EXPOSE 8000 8501

ENV API_BASE_URL=http://127.0.0.1:8000/api/v1
ENV DEMO_SEND_MODE=true

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port 8000 & sleep 3 && streamlit run frontend/app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true"]
