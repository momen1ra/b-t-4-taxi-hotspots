# Driver / job image: Spark distribution + Python data stack.
FROM apache/spark:3.5.6

USER root
COPY requirements.txt /tmp/requirements.txt
# pyspark itself comes from the apache/spark image (SPARK_HOME) - version 3.5.6
RUN pip3 install --no-cache-dir --upgrade pip \
 && pip3 install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /project
