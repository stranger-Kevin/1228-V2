FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY frontend ./frontend
ENV PYTHONUNBUFFERED=1 STREAMLIT_SERVER_RUNNING=true
CMD exec streamlit run frontend/app.py --server.port=${PORT:-8080} --server.address=0.0.0.0 --server.headless=true
