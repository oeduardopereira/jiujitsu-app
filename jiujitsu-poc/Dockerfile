FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY frontend frontend
COPY scripts scripts
RUN groupadd -g 10001 tatame && useradd -u 10001 -g tatame -M -s /usr/sbin/nologin tatame && mkdir -p /app/data && chown -R tatame:tatame /app/data
USER tatame
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
