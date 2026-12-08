FROM python:3.12-alpine
RUN apk add --no-cache postgresql-client
WORKDIR /app
COPY server.py /app/server.py
USER 10001:10001
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "/app/server.py"]
