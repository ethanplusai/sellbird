# SPEC 02: Calificación por Avatar, Envío Omnicanal (Email + WhatsApp) y Cadencias

## 1. Contexto
Con los leads limpios en SQLite, debemos clasificarlos según los avatares definidos en `workspaces/quolix/avatars.yaml`, generar mensajes personalizados con IA apoyados en `knowledge_base.md`, y ejecutar secuencias coordinadas de Email y WhatsApp con frenos de seguridad anti-spam.

## 2. Requerimientos Funcionales
1. **Clasificación y Scoring por Avatar (`src/pipelines/qualify.py`):**
   - Leer `avatars.yaml` y `knowledge_base.md`.
   - Evaluar cada lead en estado `NEW_ENRICHED` mediante un LLM con salida estructurada (`Pydantic`): asignar `avatar_id`, `fit_score` (0-100), `pain_points_detected` (lista corta) y `recommended_channel_sequence` (`WA_FIRST`, `EMAIL_FIRST`, `EMAIL_ONLY`, `WA_ONLY`).
   - Leads con `fit_score < 60` pasan a `DISCARDED_LOW_FIT`.
2. **Generador de Mensajes Personalizados (`src/pipelines/copywriter.py`):**
   - Generar para cada toque de la cadencia el borrador de WhatsApp (máximo 320 caracteres, tono natural conversacional en español neutro/colombiano sin jerga robótica) y/o Email (asunto corto < 50 chars + cuerpo < 120 palabras).
   - **Modo Aprobación Humana (`approval_required: true` por defecto):** Los mensajes generados quedan en estado `PENDING_APPROVAL` hasta que se aprueben por CLI o dashboard antes de habilitar su envío.
3. **Motor de Cadencias y Orquestador Omnicanal (`src/pipelines/outreach_worker.py`):**
   - Cadencia estándar de 4 toques configurable por avatar (ej. Día 0, Día 3, Día 7, Día 12).
   - **Coordinación Cruzada:** Un mismo lead nunca recibe Email y WhatsApp el mismo día. Si el lead entra en estado `REPLIED`, `OPT_OUT`, `DEMO_SCHEDULED` o `WON`, se cancelan automáticamente todos los toques pendientes en **ambos** canales.
   - **Adaptadores de Salida (`src/providers/messaging/`):**
     - `EmailAdapter`: Reutiliza/envuelve el motor SMTP de Sellbird soportando rotación de buzones (`sender_pool`) y verificación previa de rebote.
     - `WhatsAppAdapter`: Interfaz abstracta con implementación lista para gateway HTTP REST (compatible con WhatsApp Cloud API o Evolution API vía URL/token configurables).
4. **Reglas Anti-Ban y Ventanas Horarias:**
   - Verificar antes de cada envío que la hora actual esté dentro de `business_hours` de la `timezone` del país del lead (Lunes a Viernes).
   - Aplicar límites diarios estrictos por buzón de correo (`max_emails_per_day: 25`) y por línea de WhatsApp (`max_wa_new_per_day: 20`), más espera aleatoria (`jitter`) entre 45 y 150 segundos entre envíos.

## 3. Límites y Restricciones
- **Freno de Emergencia (Circuit Breaker):** Si en un lote la tasa de error de envío de WhatsApp supera el 15% o los rebotes de Email superan el 3%, pausar automáticamente ese canal (`channel_paused = True`) y emitir alerta crítica.
- **Opt-out Inmutable:** Cualquier lead marcado en `suppression_list` queda bloqueado permanentemente a nivel de teléfono E.164 y dominio.

## 4. Evals y Pruebas de Verificación (`tests/test_spec02.py`)
- **Eval 1 (Freno Omnicanal):** Simular un lead en `CONTACTED_1` con toque 2 de Email y toque 3 de WhatsApp programados; inyectar evento de respuesta por WhatsApp y verificar que tanto el Email como el WhatsApp pendientes pasan a `CANCELLED_ON_REPLY`.
- **Eval 2 (Ventana Horaria):** Simular ejecución a las 22:00 hora Bogotá y domingo 10:00 a.m.; confirmar que `outreach_worker` envía 0 mensajes y mantiene los leads en cola.
- **Eval 3 (Calidad y Límites de Copy):** Evaluar sobre 5 leads mock que ningún mensaje de WhatsApp generado excede 320 caracteres, no contiene placeholders sin reemplazar (`[Nombre]`, `{empresa}`), y menciona un dato real del lead.
- **Eval 4 (Circuit Breaker):** Simular 4 fallos consecutivos en el `WhatsAppAdapter` y verificar que el circuito se abre y detiene los envíos restantes del lote.
