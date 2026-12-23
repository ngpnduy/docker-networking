FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends iperf3 nmap curl ca-certificates procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY server.py bench.py /app/
USER 10001:10001
EXPOSE 8000
CMD ["python", "server.py"]
