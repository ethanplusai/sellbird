# SPEC 01: Descubrimiento con Apify y enriquecimiento con Nimbleway dentro de Sellbird

## Intención
Que Sellbird encuentre inmobiliarias en Google Maps (por país/ciudad/zona), con teléfonos
limpios y WhatsApp candidato, y que esos leads aparezcan en su dashboard como cualquier otra empresa.

## Contexto
- `DiscoveryProvider` (`collectors/discover.py`): una subclase con `key`, `env_keys`, `estimate()` y
  `async fetch(client, env, query) -> list[Business]`. Se registra en `PROVIDERS`. El resto
  (estimar antes de gastar, tope `--max-spend`, filtro de basura, dedupe por dominio/`external_id`,
  `Company` en SQLite) lo hace Sellbird.
- `Business.phone` es un texto; `Company.phone` también. No hay tipo de teléfono.
- La lectura de sitios (correo, equipo, señales) ya la hace Sellbird con `public_http`.
- Nimbleway sirve para páginas que `public_http` no logra leer (bloqueos/JS) sin usar navegador propio.

## Restricciones
- Heredadas de la SPEC 00.
- Apify: token solo por header `Authorization`, nunca en la URL; 30 s por petición, reintentos
  exponenciales; `maxCrawledPlacesPerSearch` por defecto 30; límite duro 100 por corrida de prueba.
- Nimbleway es opcional: si falta la clave, falla o excede cuota, el lead se guarda solo con datos
  de Apify y queda marcado como enriquecimiento parcial; el lote nunca se rompe.
- Descartar sin contacto: sin correo válido ni móvil válido y con enriquecimiento completo, el lead
  se registra como descartado y no entra a la cola de prospección.
- No tocar el envío de correo ni los webhooks (SPEC 02/03).

## Ejecución
1. `sellbird/phones.py`: normalizador LATAM a E.164 con `phonenumbers`; tipo `MOBILE`/`LANDLINE`/`INVALID`
   decidido por la librería (no por prefijos fijos); `031 6012345` = marcación antigua (03 + indicativo 1).
2. `ApifyMaps` (provider `apify_maps`, `env_keys = ("apify_token",)`): inicia el actor, espera con
   polling, lee el dataset, devuelve `Business` con teléfono normalizado y `external_id=apify:<placeId>`.
3. `workspaces/quolix/icp.example.yaml`: industrias, variantes y zonas (Chapinero, Usaquén...) en el
   formato `icp:` de Sellbird; ya produce las `DiscoveryQuery` sin código nuevo.
4. `NimbleFetcher`: alternativa a `public_http` para el paso de perfil, activada solo con `NIMBLE_API_KEY`
   y con la URL ya validada por Sellbird.
5. Eliminado el motor paralelo `src/` y sus evals; los casos viven en `tests/test_latam_discovery.py`.
   Estado: todos hechos. El paso 4 es `sellbird/integrations/nimble.py`, enganchado en `ProfileCollector._get` y `Scout._fetch` solo cuando un sitio devuelve un desafío anti-bot; la URL pasa antes por `assert_public_url` (`public_http.py`).

## Evals (`tests/test_latam_discovery.py`, sin red real)
1. **Teléfonos CO:** 10 formatos sucios con resultado exacto (`310 555 1234`, `031 6012345`,
   `+57 (320) 999-8877`, `576042223344`, `0057 315 777 8899`, `(601) 744 5566`, cortos, texto, vacío,
   `+57 360 123 4567`).
2. **Apify:** con transporte simulado, el provider arranca, espera, lee y devuelve los `Business`;
   el token no aparece en ninguna URL; respeta el límite.
3. **Idempotencia:** ejecutar el descubrimiento dos veces con el mismo fixture deja N empresas únicas.
4. **Fallback:** Nimbleway 429/500 -> el lote termina, lead con enriquecimiento parcial, sin descartarlo
   si falta información.
5. **Sin SSRF extra:** una URL a `127.0.0.1`/`169.254.169.254` en el sitio de un lead no genera petición
   (cubierto por `public_http`; el test lo comprueba de punta a punta).
6. **Estimación:** `sellbird discover --estimate --provider apify_maps` informa costo sin llamar a la red.

## Reparación
- Eval 1 falla en un caso: ajustar la regla de limpieza en `phones.py` y agregar el caso; nunca tocar
  el resultado esperado para que pase sin justificarlo.
- Apify cambia el esquema de salida: actualizar solo el mapeo `item -> Business` y el fixture.
- Nimbleway cambia de endpoint: cambiar solo `NimbleFetcher`; el fallback debe seguir pasando.
- Si el dashboard no muestra los leads: comprobar que `_upsert` los creó (`sellbird companies`).

## Evidencia
Salida de pytest con los 6 evals, `bandit` limpio y, en la corrida real, el resumen de conteos
(`sellbird discover` + `sellbird status`) de `--limit 20` en Bogotá, solo números, sin nombres.
