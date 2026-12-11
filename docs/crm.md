# Sellbird como CRM multi-proyecto, todo en Docker

En tu máquina solo hace falta Docker. Los comandos se ejecutan en una terminal, dentro de la carpeta del repo.

1. **Claves** (no se versionan): `cp crm.env.example crm.env` y pega en ese archivo
   `APIFY_TOKEN=...` (y `NIMBLE_API_KEY=...` cuando exista el paso de Nimbleway). No las pegues en chats.
2. **Levantar**: `docker compose -f docker-compose.crm.yml up -d --build`
3. **Abrir el dashboard**: `docker compose -f docker-compose.crm.yml exec crm sellbird dashboard --url`
   imprime el enlace privado (`http://127.0.0.1:5555/#token=...`); ábrelo en tu navegador.
4. **Elegir el proyecto** (cada proyecto es una carpeta en `workspaces/`):
   `docker compose -f docker-compose.crm.yml exec crm sellbird workspace list` y
   `docker compose -f docker-compose.crm.yml exec crm sellbird workspace apply quolix`.
   Carga la búsqueda del proyecto (industrias, variantes y zonas) en la configuración de Sellbird y deja una copia `.bak`.
   Nunca toca el envío de correos ni las bajas.
5. **Descubrir, primero sin gastar** (una zona y 20 lugares por búsqueda para la primera prueba):
   ```
   docker compose -f docker-compose.crm.yml exec crm sellbird discover --provider apify_maps --estimate --city "Chapinero, Bogotá" --limit 20
   docker compose -f docker-compose.crm.yml exec crm sellbird discover --provider apify_maps --max-spend 1.00 --city "Chapinero, Bogotá" --limit 20
   ```
   Las empresas aparecen en el dashboard (Personas / Empresas). Sin `--city` usa todas las zonas del proyecto.
6. **Volver a leer empresas ya encontradas, sin pagar Apify**: `sellbird signals --confirm free` (activa las señales nuevas de
   WhatsApp, fijo, correo e Instagram) y `sellbird profile --stale-days 0` (relee los sitios; es gratis). Con `NIMBLE_API_KEY`
   en `crm.env`, los sitios que no muestran contactos en su HTML se piden renderizados a Nimbleway. Después, el registro con
   teléfono, tipo, WhatsApp, correos del sitio e Instagram:
   ```
   docker compose -f docker-compose.crm.yml exec crm sellbird companies --out data/exports/registro.csv
   docker compose -f docker-compose.crm.yml exec -T crm cat data/exports/registro.csv > registro.csv
   ```
7. **Apagar**: `docker compose -f docker-compose.crm.yml down` (los datos quedan en el volumen `crm-home`).

8. **Conectar Claude (el cerebro)**, una sola vez: `docker compose -f docker-compose.crm.yml exec -it crm claude`
   abre el inicio de sesión; abre el enlace que muestra en tu navegador, inicia sesión con tu cuenta
   de Claude (plan Max) y pega el código. La sesión queda en el volumen `crm-home`.
   Verifica con `docker compose -f docker-compose.crm.yml exec crm sellbird status --check`.

Notas: la imagen no incluye Playwright ni navegadores (LinkedIn queda desactivado). Con `NIMBLE_API_KEY`
en `crm.env`, los sitios que bloquean a Sellbird se leen a través de Nimbleway; sin la clave, nada cambia.


## Limpiar empresas que ya no cumplen los filtros

Los filtros (portales, franquicias, `exclude_domains`, `exclude_names`) solo aplican a
empresas nuevas. Para aplicarlos a las que ya tienes:

```bash
# 1. Ver qué se quitaría (no cambia nada)
docker compose -f docker-compose.crm.yml exec crm sellbird companies prune
# 2. Hacerlo de verdad
docker compose -f docker-compose.crm.yml exec crm sellbird companies prune --apply
```

Añade `--domain ejemplo.com` o `--name "Marca"` (repetibles) para excluir otras a mano.
Las empresas sin contactos se borran; las que ya tienen contactos se conservan y su
dominio queda suprimido (no se les escribe).


## Qué hace cada herramienta

| Herramienta | Para qué | Clave en `crm.env` |
|---|---|---|
| **Sellbird** | Lee cada web, califica el encaje, busca y verifica correos, escribe borradores y espera tu aprobación | (ninguna; usa tu Claude) |
| **Apify** | Encuentra los negocios en Google Maps (nombre, teléfono, web, valoración) | `APIFY_TOKEN` |
| **Nimbleway** | Lee webs que bloquean a Sellbird o que cargan sus contactos con JavaScript | `NIMBLE_API_KEY` |

Ver el estado y el uso: `docker compose -f docker-compose.crm.yml exec crm sellbird tools`,
o en el dashboard: Set up → Sending and keys → *Data tools* (ahí también puedes pegar las claves).

Modo de Nimbleway (`icp.page_reader` en el workspace): `fallback` solo cuando un sitio bloquea;
`always` además lee la página principal de **cada** empresa (una petición por empresa, el
workspace de Quolix lo usa así). Se aplica con `sellbird workspace apply quolix` y se nota
la próxima vez que se leen los sitios (`sellbird profile --stale-days 0`).
