FROM python:3.9-slim

WORKDIR /app

# Install Java (required for PySpark)
RUN apt-get update && \
    apt-get install -y default-jre-headless procps && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Set JAVA_HOME environment variable
ENV JAVA_HOME=/usr/lib/jvm/default-java

RUN pip install pyspark==3.5.0 delta-spark==3.2.0 pyyaml==6.0.1 pytest==7.4.0

COPY ./src /app/src
COPY ./config /app/config
COPY ./data /app/data

# Default command (can be overridden)
CMD ["python", "src/main.py", "--config-path", "config/config-local.yaml"]