FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    torch==2.7.0 --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir \
    fastapi[standard]==0.115.12 \
    sentence-transformers==4.1.0

COPY main.py .

ENV HF_HOME=/data
EXPOSE 80

CMD ["fastapi", "run", "main.py", "--host", "0.0.0.0", "--port", "80"]
