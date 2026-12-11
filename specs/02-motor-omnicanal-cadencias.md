# SPEC 02: WhatsApp como segundo canal y cadencias cruzadas sobre el outbox de Sellbird

## Intención
Contactar a cada inmobiliaria por correo y/o WhatsApp con la misma cola de aprobación humana,
sin que reciba ambos el mismo día y parando todo al primer indicio de respuesta.

## Contexto
- Sellbird ya tiene `outbox` (pending_review -> approved -> sent), límites diarios, horario de
  silencio, `gate.py` previo al envío, parada al responder, bajas y rebotes. Solo para correo (y SMS con consentimiento).
- Falta: canal WhatsApp, calificación específica de inmobiliarias y orden de canales por lead.

## Restricciones
- Heredadas de la SPEC 00. Aprobación humana siempre en WhatsApp.
- Solo WhatsApp Business (plantillas aprobadas / ventana de 24 h); nada de números personales ni automatización no oficial.
- Un lead no recibe correo y WhatsApp el mismo día; `REPLIED`, `OPT_OUT`, `DEMO_SCHEDULED` o `WON`
  cancelan los toques de ambos canales.
- Si el origen del número no es verificable, no se envía.

## Ejecución
1. Columna `channel` en `outbox` (migración idempotente) y un `MessageChannel` con `send()` para
   correo (existente) y WhatsApp (`providers/whatsapp`, gateway configurable).
2. Calificación de inmobiliarias: skills/prompts en `workspaces/quolix/` (señales: sin botón de WhatsApp,
   portales externos, atención lenta); `fit_score` y secuencia recomendada (`WA_FIRST`, `EMAIL_FIRST`,
   `EMAIL_ONLY`, `WA_ONLY`).
3. Reglas de cadencia en una función pura (`cadence.py`) con la regla de un canal por día y horario por país.
4. Mapeo de etapas Sellbird <-> estados del CRM en un solo módulo.

## Evals
1. **Freno omnicanal:** lead con toque 2 de correo y toque 3 de WhatsApp pendientes; llega respuesta por
   WhatsApp -> ambos pasan a cancelados.
2. **Un canal por día:** dos toques programados el mismo día en canales distintos -> el segundo se mueve al día siguiente hábil.
3. **Horario por país:** nada se envía fuera de `business_hours` del mercado (zona `America/Bogota`).
4. **Aprobación:** con `require_approval` activo no sale ningún WhatsApp sin aprobar.
5. **Calificación:** conjunto de leads ficticios -> `fit_score < 60` queda descartado por bajo encaje.

## Reparación
- Eval 1 falla: revisar el orden (cancelar antes de reprogramar) y que la cancelación sea transaccional.
- Eval 3 falla: usar siempre la zona del mercado, no la del servidor.
- Si el gateway devuelve error: marcar el toque como fallido, no reintentar más de lo configurado, nunca enviar por otro canal sin aprobación.

## Evidencia
Pytest verde de los 5 evals, y una cola de ejemplo (conteos) visible en Pendientes de aprobación del dashboard.
