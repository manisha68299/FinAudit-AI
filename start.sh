#!/bin/sh
set -e
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
exec streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 10000 --server.headless true