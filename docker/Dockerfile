FROM apache/spark:3.5.7-python3
USER root
RUN python3 -m pip install --no-cache-dir \
    requests==2.32.4 \
    openpyxl==3.1.5 \
    jupyterlab==4.2.5 \
    ipykernel==6.29.5 \
    nbconvert==7.16.6 \
    duckdb==1.1.3
WORKDIR /workspace
