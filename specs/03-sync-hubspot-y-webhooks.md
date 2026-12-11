# SPEC 03: HubSpot como tablero comercial y webhooks de respuesta

## Intención
Que los socios vean y muevan el embudo en HubSpot (plan gratuito) y que las respuestas por WhatsApp y
correo detengan la automatización y actualicen el estado en tiempo real.

## Contexto
- Sellbird ya emite eventos (nueva respuesta, lead, reserva, cambio de etapa) con firma HMAC hacia
  direcciones configuradas (`webhooks:`, `events.py`) y tiene un gancho `handoff`. No aloja endpoints públicos.
- La clasificación de intención de respuestas de correo ya existe (Handler); falta para WhatsApp.

## Restricciones
- Heredadas de la SPEC 00. HubSpot es la fuente de verdad comercial; SQLite de Sellbird, el motor de ejecución.
- Servicio de webhooks entrante separado, mínimo (FastAPI), con verificación de firma antes de procesar
  y sin endpoints administrativos ni trazas en errores 500.
- Límite de la API gratuita de HubSpot: máx. 8 req/s con cola de reintentos ante 429.
- Una edición manual en HubSpot (deal movido a avanzado/cerrado) detiene la cadencia.

## Ejecución
1. `integrations/hubspot.py`: cliente con throttling; `PATCH` si el contacto existe, `POST` si no.
2. Suscriptor de los eventos de Sellbird que sincroniza etapas hacia HubSpot.
3. Servicio `webhooks` (contenedor propio): `/webhooks/whatsapp`, `/webhooks/email-reply`; clasifica
   `INTERESTED`, `OBJECTION`, `REFERRAL`, `OPT_OUT` y actúa (pausar, tarea, baja).
4. Sincronización inversa antes de cada seguimiento.

## Evals
1. Firma HMAC inválida o ausente -> 401 y cero escrituras.
2. Clasificador: 12 respuestas simuladas (3 por categoría, con modismos colombianos) con >= 90 % de aciertos y acción correcta.
3. Idempotencia: sincronizar dos veces el mismo lead -> un `PATCH`, ningún duplicado.
4. Edición manual: deal movido a "Demo agendada" -> el siguiente seguimiento no se envía.
5. Throttling: 50 sincronizaciones simultáneas no superan 8 req/s y reintentan tras un 429.

## Reparación
- Eval 2 bajo 90 %: ampliar ejemplos en el prompt y reglas léxicas para `OPT_OUT` (es el caso crítico: ante duda, tratar como baja).
- Duplicados en HubSpot: buscar siempre por correo/teléfono E.164 antes de crear.
- Webhook con firma válida pero payload desconocido: responder 200 sin acción y registrar tipo (sin contenido).

## Evidencia
Pytest verde de los 5 evals y un contacto de prueba (ficticio) que pasa por las etapas en el HubSpot del usuario, descrito con conteos.
