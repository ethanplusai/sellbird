# SPEC 00: Arquitectura Global, Restricciones y Seguridad (Fork Sellbird - MVP Lean)

## 1. Objetivo del Proyecto
Adaptar el repositorio base `ethanplusai/sellbird` (ex-Harvey) para construir un motor liviano de prospección B2B omnicanal (Email + WhatsApp) enfocado inicialmente en **Quolix** (agente IA de agendamiento y ventas por WhatsApp para pymes inmobiliarias en LATAM, empezando por Colombia), pero estructurado por `workspaces/` para escalar luego a otros productos sin reescribir el núcleo.

## 2. Arquitectura MVP Lean (Restricción Crítica de Infraestructura)
- **CERO navegadores en VPS:** Prohibido instalar o ejecutar Playwright, Puppeteer o Chromium dentro de nuestros contenedores o VPS. Toda la extracción web y de Google Maps se delega vía API a **Apify** y **Nimbleway**.
- **Sin servicios pesados 24/7:** Usar **SQLite** (modo WAL activado) en lugar de PostgreSQL/Redis para esta fase MVP. El motor corre como tareas por lotes (*batch/cron*) en horarios laborales, salvo un micro-endpoint ligero (FastAPI) para recibir webhooks de respuestas y salud.
- **CRM Central en la Nube:** **HubSpot CRM** es la fuente de verdad comercial para el equipo. Sellbird actúa como motor de ejecución y sincroniza estados/contactos con HubSpot vía API.
- **Stack:** Python 3.11+, `uv` para gestión de dependencias, Docker ligero (`python:3.11-slim`), `pydantic` v2 para validación estricta de datos.

## 3. Reglas de Seguridad y DevSecOps (Obligatorias en cada PR/Commit)
- **Cero secretos en código o `.env` versionados:** Toda credencial (`APIFY_TOKEN`, `NIMBLE_API_KEY`, `HUBSPOT_TOKEN`, `WHATSAPP_TOKEN`, `SMTP_PASS`) se lee únicamente de variables de entorno en tiempo de ejecución. Incluir configuración para `gitleaks`.
- **Protección Anti-SSRF:** Cualquier URL extraída de Google Maps o webs de terceros debe validarse antes de ser consultada: bloquear esquemas distintos a `http/https` y bloquear resolución DNS hacia rangos privados/loopback (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`).
- **Higiene de Logs (Ley 1581 Habeas Data):** Prohibido imprimir teléfonos completos, correos electrónicos, cuerpos de mensajes o tokens en `stdout`/logs. Implementar un filtro de enmascaramiento (ej. `+57300***4567`).
- **Contenedores Endurecidos:** Todo `Dockerfile` debe ejecutar con usuario no-root (`USER appuser`), sin paquetes innecesarios, y pasar auditoría con `bandit`, `semgrep`, `checkov` y `trivy`.

## 4. Estructura de Carpetas Esperada
```text
/
├── workspaces/
│   └── quolix/
│       ├── markets.yaml        # Países, ciudades, barrios y prefijos (CO primero)
│       ├── avatars.yaml        # Definición de avatares inmobiliarios, canales y tonos
│       ├── knowledge_base.md   # Propuesta de valor, objeciones y límites de Quolix
│       └── prompts/            # Plantillas de prompts para Email y WhatsApp
├── src/
│   ├── core/                   # Modelos Pydantic, SQLite WAL, seguridad/SSRF, logger
│   ├── providers/
│   │   ├── discovery/          # Interfaces y adaptadores: ApifyProvider, NimbleProvider
│   │   ├── messaging/          # Adaptadores Email (SMTP/IMAP) y WhatsApp Gateway
│   │   └── crm/                # HubSpotClient (sincronización bidireccional)
│   ├── pipelines/              # Batch jobs: ingest, enrich, outreach, inbound_sync
│   └── api/                    # Micro-servidor FastAPI solo para webhooks entrantes
├── tests/                      # Unit tests, integration mocks y evals
└── specs/                      # Especificaciones del proyecto
```

## 5. Criterio de Aceptación Global
Claude Code NO debe modificar carpetas fuera del alcance de la spec activa ni agregar dependencias pesadas sin justificación explícita. Antes de dar por terminada cada spec, debe ejecutar `pytest`, `bandit -r src/` y verificar que no haya errores de tipado o linting.
