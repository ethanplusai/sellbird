# SPEC 03: Sincronización con HubSpot CRM y Receptor Inteligente de Respuestas

## 1. Contexto
HubSpot CRM (plan gratuito) es el tablero comercial central donde los socios gestionan el embudo de ventas. Sellbird debe sincronizar cada lead calificado/contactado hacia HubSpot y escuchar respuestas entrantes (WhatsApp y Email) para clasificar intención con IA, detener automatizaciones y actualizar el estado en HubSpot en tiempo real.

## 2. Requerimientos Funcionales
1. **Cliente HubSpot Idempotente (`src/providers/crm/hubspot_client.py`):**
   - Usar la API v3 de HubSpot (`Contacts`, `Companies`, `Deals` y `Notes/Engagements`).
   - **Upsert sin duplicados:** Buscar contacto por `email` o `phone` (E.164) antes de crear. Guardar el `hubspot_contact_id` y `hubspot_deal_id` en SQLite.
   - **Mapeo de Pipeline:** Sincronizar cambios de estado de SQLite hacia etapas del Deal en HubSpot (`CONTACTED` -> *Contactado*, `REPLIED_HOT` -> *En Conversación*, `DEMO_SCHEDULED` -> *Demo Agendada*, `DISCARDED` -> *Cerrado Perdido*).
   - **Registro de Actividad:** Cada correo o WhatsApp enviado o recibido se registra como una Nota/Actividad en la ficha del contacto en HubSpot para que ambos socios vean el historial completo.
   - **Sincronización Inversa (HubSpot -> Sellbird):** Antes de ejecutar un *follow-up*, consultar si el contacto/deal en HubSpot fue movido manualmente por un socio a una etapa avanzada o marcada como cerrada; si es así, detener la cadencia en SQLite.
2. **Receptor de Webhooks y Clasificador de Intención (`src/api/webhooks.py`):**
   - Endpoint FastAPI ligero (`/webhooks/whatsapp` y `/webhooks/email-reply`).
   - **Validación de Firma:** Verificar cabecera `X-Hub-Signature-256` / HMAC secreto antes de procesar cualquier payload; rechazar con `401` si la firma es inválida.
   - **Clasificación IA de Respuesta:** Ante un mensaje entrante de un lead conocido, clasificar en una de 4 intenciones:
     - `INTERESTED` (pide info, precio, demo): pausar cadencia, mover Deal en HubSpot a *En Conversación*, disparar alerta inmediata (webhook Telegram/Slack).
     - `OBJECTION` (tiene dudas o ya usa otra herramienta): pausar cadencia, registrar objeción en tabla `market_objections` y en nota de HubSpot.
     - `REFERRAL` (da contacto de otro decisor): pausar contacto actual y crear tarea en HubSpot con los datos del nuevo contacto.
     - `OPT_OUT` (*no me interesa*, *stop*, *eliminar*): agregar inmediatamente a `suppression_list`, pausar cadencia y marcar en HubSpot como *No contactar*.

## 3. Límites y Restricciones
- **Rate Limit de HubSpot API:** Respetar el límite de la API gratuita de HubSpot (máximo 100 requests cada 10 segundos) implementando *throttling* (máx. 8 req/seg) y cola de reintentos ante códigos `429`.
- **Seguridad del Endpoint:** El servidor FastAPI no debe exponer endpoints administrativos sin autenticación ni devolver stacktraces en errores `500`.

## 4. Evals y Pruebas de Verificación (`tests/test_spec03.py`)
- **Eval 1 (Firma HMAC):** Enviar payload de webhook con firma inválida y sin firma; verificar respuesta HTTP `401` y cero escrituras en BD.
- **Eval 2 (Clasificador de Intención):** Probar un dataset de 12 respuestas reales simuladas (3 por cada categoría: `INTERESTED`, `OBJECTION`, `REFERRAL`, `OPT_OUT`, incluyendo modismos colombianos como *"Ahorita no gracias, quítenme de ahí"* o *"Escríbale a mi socia al 311..."*) y exigir >= 90% de precisión en la clasificación y ejecución de la acción asociada.
- **Eval 3 (Idempotencia HubSpot):** Simular doble sincronización del mismo lead y verificar que se actualiza el contacto existente (`PATCH`) en lugar de crear un duplicado (`POST`).
- **Eval 4 (Respeto a Edición Manual en HubSpot):** Simular que un socio movió un Deal manualmente en HubSpot a `Demo Agendada`; ejecutar el worker de *follow-up* y confirmar que no envía el siguiente mensaje automático.
