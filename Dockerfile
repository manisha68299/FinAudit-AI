FROM python:3.12-slim
WORKDIR /code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["/bin/sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 127.0.0.1 --port 8000 & streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port ${PORT:-10000} --server.headless true"]


