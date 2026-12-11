# SPEC 04: Plataforma multimercado, en español, con pasos guiados y canales fáciles de conectar

## Intención
Que alguien que abre el dashboard sepa **en qué paso está y cuál sigue**, lo vea en español, elija
**en qué mercado** prospecta (LATAM hoy; USA, Canadá y Europa después), y conecte **correo y WhatsApp**
pegando una clave, sin pasos técnicos. Todo sobre las pantallas que Sellbird ya tiene, reajustadas.

## Contexto
- El dashboard (`sellbird/web/`: `index.html`, `app.js`, `app.css`) ya tiene el dock (Hoy, Salientes,
  Entrantes, Personas, Calendario, Números, Configuración), la tarjeta "Finish setting up" en Hoy,
  la pantalla Envío y claves y la de Buscar negocios. **No se crean pantallas nuevas**: se reutilizan.
- La config `sellbird.local.yaml` manda; los workspaces solo aportan `icp, product, persona, writer`.
- Sellbird solo envía por correo; el envío exige aprobación humana y respeta bajas, rebotes y límites.
- Somos partners de Meta: manejamos nosotros las plantillas y la API Cloud de WhatsApp.

## Restricciones
- Heredadas de las SPEC 00 a 03 (Docker, sin secretos en chats ni en el repo, datos ficticios en
  pruebas, nada se envía sin aprobación, WhatsApp solo a quien dio consentimiento o ya respondió).
- Sin dependencias nuevas de frontend ni paso de build: JS y CSS planos.
- Lo que no esté traducido sigue en inglés; nunca se rompe una pantalla por una traducción faltante.
- Las reglas legales de cada país las escribe un humano y las revisa un abogado; el código solo las aplica.
- Cada fase es un PR pequeño con pruebas; Angel valida cada una antes de empezar la siguiente.

## Ejecución (fases)
**Fase 1: español.** Selector de idioma en Configuración; diccionario `i18n-es.js` aplicado sobre el
texto en pantalla; idioma por defecto desde `writer.language` (`es` en el workspace de Quolix).
Estado: hecho.

**Fase 2: pasos guiados.** Reajustar la tarjeta "Finish setting up" de Hoy como una barra de 7 pasos
numerados: 1 Conectar herramientas, 2 Buscar empresas, 3 Revisar datos, 4 Calificar, 5 Aprobar
borradores, 6 Enviar, 7 Respuestas. El estado de cada paso sale de datos que ya existen (claves,
empresas, señales, bandeja de salida, envíos, respuestas). Muestra el paso actual y el siguiente, y
cada paso abre su pantalla. Mismo estilo visual que las tarjetas actuales.

**Fase 3: mercados.** `markets/<código>.yaml` por país: prefijo telefónico, zona horaria, horario hábil,
idioma, términos de búsqueda, ciudades y zonas, norma aplicable (`habeas_data`, `can_spam`, `casl`,
`gdpr`) y texto legal. `sellbird market list|apply <código>` y un selector en Buscar negocios que
rellena ciudades y términos y muestra la estimación de costo del país antes de ejecutar. Primeros:
CO, MX, PE, CL, AR, US, CA, ES. Varios países a la vez suman costo y se estima antes.

**Fase 4: correo fácil.** En Envío y claves, formulario simple con presets (Gmail/Workspace con
contraseña de aplicación, Outlook, Zoho) que rellenan servidor y puerto, y botón "Probar conexión"
(SMTP e IMAP) con el error en palabras claras. Usa el proveedor SMTP existente.

**Fase 5: cumplimiento y redacción por país.** El mercado decide el pie del correo (baja y origen del
dato: Habeas Data, CAN-SPAM, CASL, GDPR), el idioma del redactor, el tuteo o usted, y las horas de
envío por zona horaria. La puerta previa al envío bloquea lo que la norma del país no permita.

**Fase 6: WhatsApp (API Cloud de Meta).** Interfaz `WhatsAppProvider` con una implementación Meta
(token y ID de número en `crm.env` o en el dashboard, nunca en el chat), plantillas aprobadas, envío por la
misma bandeja de aprobación, una sola vía por día, parar al responder, y recepción por webhook con
firma verificada. Después, HubSpot (SPEC 03).

## Evals
1. **Español:** una clave inexistente deja el texto en inglés; cambiar de idioma restaura el original.
2. **Pasos:** con una base vacía el paso actual es el 1; con claves y sin empresas, el 2; con borradores
   pendientes, el 5; nunca hay dos pasos actuales.
3. **Mercados:** cada archivo carga y valida; un país sin norma conocida se rechaza; la estimación por
   país coincide con la del proveedor y respeta el tope.
4. **Correo:** el botón de prueba distingue clave mala, servidor inalcanzable y éxito, sin mostrar la clave.
5. **Cumplimiento:** un correo para un mercado sin su pie legal no sale de la bandeja.
6. **WhatsApp:** sin consentimiento o fuera de horario no se envía; una firma de webhook inválida se
   rechaza; el token no aparece en logs.
Toda la suite existente sigue en verde en cada fase.

## Reparación
- Una traducción rota: quitar la línea del diccionario; el texto vuelve a inglés.
- Un paso mal calculado: el paso es solo lectura, se corrige la consulta sin tocar datos.
- Un mercado mal configurado: `sellbird market apply` guarda `.bak` y se vuelve al anterior.
- Una prueba de correo que falla: el mensaje dice qué campo revisar; no se guarda nada hasta que pasa.
- Una plantilla de WhatsApp rechazada por Meta: el mensaje queda detenido en la bandeja con el motivo.

## Evidencia
- Por fase: PR con pruebas nuevas, suite completa en verde, captura del dashboard en español y
  entrada en `CHANGELOG.md`.
- Fase 2: captura de la barra con cada paso en sus estados.
- Fase 3: salida de `sellbird market list` y de una estimación por país.
- Fase 6: prueba con el número de pruebas de Meta, con conteos y sin datos reales en el repo.
