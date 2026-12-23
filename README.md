# workspace-manager-poc

POC de la práctica final de GPI-II. Parte de [famel/WorkSpaceManager](https://github.com/famel/WorkSpaceManager) (se conserva su historial) y reorganiza el repositorio para entregar cada servicio por separado, con CI, SBOM y métricas DORA.

| Carpeta | Contenido |
|---|---|
| `services/<nombre>/` | Un entregable: `src`, `tests/Unit`, `tests/Integration` y `Dockerfile` |
| `apps/` | Cliente web y móvil |
| `libs/` | Código compartido: contratos (DTOs), modelos y utilidades |
| `platform/` | Base de datos, Keycloak y contenedores de operación |
| `deploy/` | Entorno de producción y monitorización (Docker Compose) |
| `tools/` | Scripts del pipeline |
| `docs/legacy/` | Documentación original |

## Reglas

- Un servicio no referencia a otro servicio; solo a `libs/`.
- Cada servicio tiene su versión y su tag: `booking-v1.2.0`.
- Todo cambio nace de un issue: rama `N-descripcion`, commit `[#N] - Descripción`.
- Todo PR lleva una sola etiqueta de versión: `semver:major`, `semver:minor`, `semver:patch` o `release:none`.
- Los límites de `quality.json` no se relajan: los avisos solo bajan y la cobertura mínima solo sube.
- Las contraseñas llegan por variables de entorno, nunca en `appsettings.json`.

## Entorno

```bash
gh auth login      # el agente necesita leer despliegues e imágenes
deploy/up.sh       # base de datos, agente, alertas y paneles
```

Gateway en `localhost:8080`, Grafana en `localhost:3000` y Prometheus en `localhost:9090`.

Al fusionar un PR en `main`, el pipeline publica solo los servicios afectados y pide su despliegue; el agente lo aplica. Para volver atrás: *Actions > Desplegar una versión publicada*. Informe DORA: `GH_TOKEN=$(gh auth token) python3 platform/ops/dora.py`.
