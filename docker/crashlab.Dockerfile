FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.34.0
COPY crashlab ./crashlab
EXPOSE 8099
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8099/health', timeout=2)"
CMD ["uvicorn", "crashlab.app:app", "--host", "0.0.0.0", "--port", "8099"]
