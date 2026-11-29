FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN groupadd --system webhook && useradd --system --gid webhook webhook
COPY receiver.py /app/receiver.py
USER webhook
EXPOSE 8080
CMD ["python", "receiver.py"]
