# SPEC 00: Sellbird como núcleo, restricciones y entorno

## Intención
Usar Sellbird (fork `Danielmc09/sellbird`) como motor de prospección **multi-proyecto** y
extenderlo para LATAM (Colombia primero): más fuentes de descubrimiento, teléfonos/WhatsApp, HubSpot.
La infraestructura es genérica (`crm`); cada proyecto (Quolix, Zenlo, Wazenda...) es solo un
workspace en `workspaces/<proyecto>/`. Primer proyecto: Quolix (agente de IA por WhatsApp para
pymes inmobiliarias).

## Contexto
- Sellbird ya aporta: `collectors/discover.py` (interfaz `DiscoveryProvider`, estimación de costo,
  tope de gasto), lectura de sitios con `public_http.py` (anti-SSRF con DNS fijado), correo
  (Gmail/M365/SMTP) con cola de aprobación (`outbox`), límites, horario de silencio, parada al
  responder, rebotes, `suppressions`, eventos/webhooks salientes y dashboard (`sellbird dashboard`).
- Datos: `data/sellbird.db` (tablas `companies`, `prospects`, `outbox`, `observations`...).
- Etapas de persona: `new -> talking -> meeting_booked -> proposal -> won/lost` (`deals.py`).
- Configuración por producto: `sellbird.yaml`, `skills/`, `prompts/`. Lo de cada proyecto vive en
  `workspaces/<proyecto>/` y se aplica sobre esos mecanismos.

## Restricciones
1. **Sin navegadores en producción.** La imagen Docker no instala Playwright/Chromium ni
   ejecuta `playwright install`. LinkedIn (`integrations/linkedin.py`) queda desactivado.
2. **Todo en Docker.** Nada se instala en la máquina del usuario. Contenedor no-root,
   sistema de archivos de solo lectura salvo `/app/data`, `cap_drop: ALL`.
3. **Cero secretos versionados.** Claves solo por `.env`/variables de entorno (ya ignorado por git);
   `gitleaks` en CI sobre los commits nuevos.
4. **Anti-SSRF.** Toda URL de terceros se lee con `public_http`; no se escribe un segundo guardián.
5. **Logs sin PII** (Ley 1581): teléfonos, correos, cuerpos de mensaje y tokens enmascarados
   (`+57300***4567`).
6. **Aprobación humana por defecto** para todo mensaje saliente, en todos los canales.
7. **Repo público:** ni datos reales de personas o negocios en código, tests, docs o PR
   (`CONTRIBUTING.md`). Fixtures ficticios (`example.com`).
8. **Cambios mínimos en `sellbird/`:** extender con clases/módulos nuevos; no reescribir el núcleo
   para poder seguir recibiendo mejoras de upstream. Licencia AGPL-3.0 se mantiene.
9. **Cerebro (Claude Max vs Codex):** decisión pendiente del usuario; nada de esta spec depende de ella.

## Ejecución
- `Dockerfile.crm` + `docker-compose.crm.yml`: imagen `python:3.11-slim` que instala las
  dependencias de Sellbird salvo Playwright, usuario `appuser`, home de Sellbird en el volumen
  `crm-home` y dashboard publicado solo en `127.0.0.1:5555`. El dashboard de Sellbird se niega
  a escuchar fuera de loopback; `scripts/crm_entry.py` reenvía el puerto interno 5556 al 5555
  del propio contenedor.
- `sellbird workspace apply <proyecto>` carga `workspaces/<proyecto>/workspace.yaml` (solo `icp`, `product`,
  `persona`, `writer`; nunca `channels` ni `compliance`). Un home de Sellbird = un proyecto; para dos proyectos
  a la vez, un contenedor y un volumen por proyecto.
- Lista blanca de contexto en `Dockerfile.crm.dockerignore`; claves en `crm.env` (ignorado por git).
- Motor paralelo `src/` retirado.

## Evals
1. La imagen se construye sin Playwright: `pip list` dentro del contenedor no lo contiene y
   `~/.cache/ms-playwright` no existe.
2. `docker compose -f docker-compose.crm.yml run --rm crm status` arranca como usuario no-root (`id -u` != 0).
3. `sellbird dashboard` responde 200 en `127.0.0.1:5555` dentro del contenedor.
4. Test de empaquetado: `pytest tests/test_packaging.py` pasa; ningún módulo importa `playwright`
   al nivel superior (grep en CI).
5. `bandit -r sellbird/ extensions` sin hallazgos nuevos y `gitleaks` limpio.

## Reparación
- Si algo importa Playwright al arrancar: volverlo importación diferida y cubrirlo con el test del eval 4.
- Si el dashboard no abre: revisar que escuche en `0.0.0.0` dentro del contenedor y que el puerto
  se publique solo a `127.0.0.1` en el host.
- Si falla escritura en `/app/data`: el volumen debe heredar `appuser`; no usar `chmod 777`.

## Evidencia
Salida de los 5 evals pegada en el PR, y captura/descripción del dashboard abierto desde Docker.
