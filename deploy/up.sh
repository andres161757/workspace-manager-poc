#!/usr/bin/env bash
# Levanta produccion (base de datos), el agente de despliegue y la monitorizacion.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p state
if [ ! -f production/.env ]; then
  # umask solo para este fichero: Prometheus tiene que poder leer state/targets.json
  (umask 077; printf 'MSSQL_SA_PASSWORD=Px%s!\nJWT_SECRET=%s\n' "$(openssl rand -hex 16)" "$(openssl rand -hex 32)" > production/.env)
fi
[ -f state/targets.json ] || echo '[]' > state/targets.json
export GH_TOKEN="${GH_TOKEN:-$(gh auth token)}"
docker compose -f production/compose.yml --env-file production/.env up -d db
docker compose -f monitoring/compose.yml --env-file production/.env up -d --build
