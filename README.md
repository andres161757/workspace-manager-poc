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
- Las contraseñas llegan por variables de entorno, nunca en `appsettings.json`.
