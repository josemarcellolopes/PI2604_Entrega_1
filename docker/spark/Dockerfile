# Imagem única usada pelo Spark Master, Spark Worker e pelo container de ETL (driver).
FROM python:3.11-slim-bookworm

ARG SPARK_VERSION=3.5.3
ARG MYSQL_CONNECTOR_VERSION=8.4.0

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    JAVA_HOME=/usr/lib/jvm/java-17-openjdk \
    PYSPARK_PYTHON=python3 \
    PYSPARK_DRIVER_PYTHON=python3 \
    TZ=America/Sao_Paulo

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps curl tini tzdata \
    && ln -s "$(dirname "$(dirname "$(readlink -f "$(which java)")")")" /usr/lib/jvm/java-17-openjdk \
    && rm -rf /var/lib/apt/lists/*

COPY etl/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir "pyspark==${SPARK_VERSION}" -r /tmp/requirements.txt

# SPARK_HOME aponta para a distribuição embarcada no pacote pyspark
RUN ln -s "$(python3 -c 'import pyspark, os; print(os.path.dirname(pyspark.__file__))')" /opt/spark
ENV SPARK_HOME=/opt/spark \
    PATH="/opt/spark/bin:/opt/spark/sbin:${PATH}"

# Driver JDBC do MySQL (usado pelo Spark para ler/gravar nas camadas)
RUN mkdir -p /opt/jars \
    && curl -fsSL -o /opt/jars/mysql-connector-j.jar \
       "https://repo1.maven.org/maven2/com/mysql/mysql-connector-j/${MYSQL_CONNECTOR_VERSION}/mysql-connector-j-${MYSQL_CONNECTOR_VERSION}.jar"

WORKDIR /opt/pi/app
COPY etl/ /opt/pi/app/

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["python3", "main.py", "--help"]
