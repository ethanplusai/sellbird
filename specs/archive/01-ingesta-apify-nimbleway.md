# SPEC 01: Pipeline de Ingesta y Enriquecimiento (Apify + Nimbleway + LATAM Normalizer)

## 1. Contexto
Necesitamos poblar la base de datos SQLite del workspace (`quolix`) extrayendo inmobiliarias desde Google Maps por país/ciudad/zona usando **Apify**, y enriqueciendo sus sitios web usando **Nimbleway** para obtener correos corporativos, líneas celulares con WhatsApp y señales de madurez digital.

## 2. Requerimientos Funcionales
1. **Configuración Multi-País (`workspaces/quolix/markets.yaml`):**
   - Soportar estructura por código ISO (`CO`, `MX`, `PE`, `CL`), definiendo: `country_code`, `calling_code` (`+57`), `timezone` (`America/Bogota`), `business_hours` (`08:30-17:30`), `search_terms` (ej. `["inmobiliaria", "finca raiz"]`), y `locations` divididas por ciudad y zonas/barrios (ej. Bogotá: Chapinero, Usaquén, Cedritos, Suba).
2. **Adaptadores de Extracción (`src/providers/discovery/`):**
   - Crear clase abstracta `DiscoveryProvider` y dos implementaciones con *retries* exponenciales y *timeouts* estrictos (30s):
     - `ApifyMapsProvider`: Lanza el actor de Google Maps pasando `searchStringsArray` (término + zona + ciudad + país) y `maxCrawledPlacesPerSearch` (configurable, default `30` para evitar consumo excesivo de créditos).
     - `NimbleEnricherProvider`: Recibe la URL del sitio web del lead (validada contra SSRF), consulta Nimbleway (`Extract`/`Crawl`) y extrae: correos electrónicos visibles, enlaces `wa.me` o `api.whatsapp.com`, teléfonos adicionales en el footer, enlaces a Instagram y detección booleana de señales (`has_whatsapp_widget`, `uses_external_portals_only`).
   - Implementar *fallback* controlado: si Nimbleway falla o supera su cuota, degradar graciosamente guardando el lead solo con los datos de Apify sin romper el lote.
3. **Normalizador de Teléfonos LATAM (`src/core/phone_normalizer.py`):**
   - Usar `phonenumbers` para parsear y convertir a formato E.164 (`+573001234567`).
   - Clasificar cada número en `phone_type`: `MOBILE` (ej. en Colombia prefijos `300-359`), `LANDLINE` (ej. en Colombia `601`, `602`, `604`, etc.) o `INVALID`.
   - Priorizar siempre el número `MOBILE` encontrado (ya sea en Google Maps o rescatado por Nimbleway en la web) como `primary_whatsapp_candidate`.
4. **Deduplicación e Idempotencia:**
   - Clave única compuesta por `(workspace_id, place_id)` y verificación secundaria por `(workspace_id, normalized_domain)` y `(workspace_id, primary_phone_e164)`. Si el lead ya existe, actualizar `last_seen_at` sin sobrescribir su estado comercial actual.

## 3. Límites y Restricciones
- **Presupuesto / Rate Limit:** Máximo 100 lugares por ejecución de prueba (`--dry-run` o `--limit 100`).
- **Descarte Temprano:** Si un lead no tiene NI correo válido NI teléfono `MOBILE` tras pasar por Apify y Nimbleway, marcar su estado como `DISCARDED_NO_CONTACT` y no pasarlo a la cola de prospección.
- **No tocar:** Lógica de envío de correos de Sellbird ni webhooks en esta spec.

## 4. Evals y Pruebas de Verificación (`tests/test_spec01.py`)
Claude Code debe implementar y pasar estas pruebas antes de cerrar:
- **Eval 1 (Normalización CO):** Probar 10 formatos sucios de teléfonos colombianos (`310 555 1234`, `031 6012345`, `+57 (320) 999-8877`, `576042223344`, números inválidos) y verificar clasificación exacta entre `MOBILE`, `LANDLINE` e `INVALID`.
- **Eval 2 (Seguridad SSRF):** Intentar pasar URLs maliciosas (`http://127.0.0.1:8000`, `http://169.254.169.254/latest/meta-data/`, `file:///etc/passwd`) al enriquecedor y verificar que lanza `SecuritySSRFError` sin realizar ninguna petición HTTP.
- **Eval 3 (Idempotencia):** Ejecutar la ingesta dos veces con el mismo fixture JSON de Apify + Nimbleway y confirmar que SQLite mantiene exactamente N registros únicos sin duplicados.
- **Eval 4 (Fallback):** Simular error HTTP 429/500 en `NimbleEnricherProvider` y verificar que el pipeline completa el lote guardando los datos base de Apify con flag `enrichment_status="PARTIAL"`.
