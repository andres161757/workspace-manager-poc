# Una imagen para el agente de despliegue, el bot de incidentes y las métricas DORA
FROM docker:29-cli
ARG TARGETARCH
RUN apk add --no-cache python3 \
 && wget -qO- https://github.com/microsoft/go-sqlcmd/releases/download/v1.11.0/sqlcmd-linux-$TARGETARCH.tar.bz2 | tar xj -C /usr/local/bin sqlcmd
WORKDIR /ops
COPY *.py ./
ENTRYPOINT ["python3", "-u"]
