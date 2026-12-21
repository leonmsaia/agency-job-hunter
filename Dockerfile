FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir 'cryptography>=42,<47' && apt-get update && apt-get install -y --no-install-recommends util-linux && rm -rf /var/lib/apt/lists/*
COPY *.py *.html *.js collect.sh /app/
ENV JOB_HUNTER_DATA=/data PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python", "app.py"]
