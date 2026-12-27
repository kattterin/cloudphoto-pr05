FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY storage.py api.py ./
ENV PORT=8080
EXPOSE 8080
USER 65534
CMD ["sh","-c","exec gunicorn -b 0.0.0.0:${PORT:-8080} --timeout 55 --workers 1 --log-level debug --capture-output --error-logfile - api:app"]
