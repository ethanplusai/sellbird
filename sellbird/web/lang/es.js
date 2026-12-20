/* es.js: Spanish (Latin America, Colombia) for the Sellbird dashboard.
 *
 * A translation layer, separate from the app's logic. The dashboard loads it
 * before app.js when SELLBIRD_DASHBOARD_LANG=es, and it translates what the
 * app paints, as it paints it:
 *
 *   1. A dictionary of exact matches (English text -> Spanish).
 *   2. Regular-expression rules for text with variable parts.
 *   3. A MutationObserver that translates what the app renders.
 *   4. Dates: 'en-US' is shown as 'es-CO' (presentation only).
 *   5. <html lang="es"> and native dialogs (alert / confirm / prompt).
 *
 * Data is never translated (names, addresses, email bodies, notes, logs):
 * see ZONAS_DE_DATOS. Nor are value, id, class or data-* attributes.
 *
 * Comments below are in Spanish, for the people who maintain the translation.
 */
(function (root) {
  'use strict';

  // ───────────────────────── 1. Diccionario ─────────────────────────

  var D = {
    "Warm up your mailbox:": "Haz el calentamiento de tu buzón:",
    "Warm up your mailbox.": "Haz el calentamiento de tu buzón.",
    "It warms a new mailbox before cold email and keeps it out of spam after, and Sellbird reads its inbox rate to tell you when you are ready.": "Calienta un buzón nuevo antes del correo en frío y después lo mantiene fuera de spam; Sellbird lee su tasa de llegada a la bandeja para decirte cuándo estás listo.",
    "TrulyInbox. It warms a new mailbox before cold email and keeps it out of spam after, and Sellbird reads its inbox rate to tell you when you are ready.": "TrulyInbox. Calienta un buzón nuevo antes del correo en frío y después lo mantiene fuera de spam; Sellbird lee su tasa de llegada a la bandeja para decirte cuándo estás listo.",
    "Check addresses before sending:": "Verifica las direcciones antes de enviar:",
    "Check addresses before sending.": "Verifica las direcciones antes de enviar.",
    "The best free tier for cold-email checks: 600 a month. For Microsoft 365 and Google Workspace domains that accept any address, add ZeroBounce too.": "El mejor plan gratuito para verificar correo en frío: 600 al mes. Para dominios de Microsoft 365 y Google Workspace que aceptan cualquier dirección, agrega también ZeroBounce.",
    "Reoon. The best free tier for cold-email checks: 600 a month. For Microsoft 365 and Google Workspace domains that accept any address, add ZeroBounce too.": "Reoon. El mejor plan gratuito para verificar correo en frío: 600 al mes. Para dominios de Microsoft 365 y Google Workspace que aceptan cualquier dirección, agrega también ZeroBounce.",
    "Check addresses before sending": "Verifica las direcciones antes de enviar",
    "Check addresses at Microsoft 365 and Google Workspace domains:": "Verifica direcciones en dominios de Microsoft 365 y Google Workspace:",
    "Check addresses at Microsoft 365 and Google Workspace domains.": "Verifica direcciones en dominios de Microsoft 365 y Google Workspace.",
    "The one that tells real addresses from fake ones at domains that accept everything. 100 free a month.": "El que distingue las direcciones reales de las falsas en dominios que lo aceptan todo. 100 gratis al mes.",
    "ZeroBounce. The one that tells real addresses from fake ones at domains that accept everything. 100 free a month.": "ZeroBounce. El que distingue las direcciones reales de las falsas en dominios que lo aceptan todo. 100 gratis al mes.",
    "Check addresses at Microsoft 365 and Google Workspace domains": "Verifica direcciones en dominios de Microsoft 365 y Google Workspace",
    "Find more businesses:": "Encuentra más negocios:",
    "Find more businesses.": "Encuentra más negocios.",
    "The most complete list of local businesses for the price: about $0.37 per 1,000, with phone, rating and whether they have a website. $1 of free credit to try it.": "La lista más completa de negocios locales por su precio: cerca de 0,37 USD por cada 1.000, con teléfono, calificación y si tienen sitio web. 1 USD de crédito gratis para probarlo.",
    "DataForSEO. The most complete list of local businesses for the price: about $0.37 per 1,000, with phone, rating and whether they have a website. $1 of free credit to try it.": "DataForSEO. La lista más completa de negocios locales por su precio: cerca de 0,37 USD por cada 1.000, con teléfono, calificación y si tienen sitio web. 1 USD de crédito gratis para probarlo.",
    "Find more businesses": "Encuentra más negocios",
    "Find the right person at each one:": "Encuentra a la persona indicada en cada uno:",
    "Find the right person at each one.": "Encuentra a la persona indicada en cada uno.",
    "Its domain search learns a company's address pattern in one lookup, so Sellbird checks one address instead of guessing. 25 searches a month free.": "Su búsqueda por dominio aprende el patrón de direcciones de una empresa en una sola consulta, así Sellbird verifica una dirección en vez de adivinar. 25 búsquedas gratis al mes.",
    "Hunter. Its domain search learns a company's address pattern in one lookup, so Sellbird checks one address instead of guessing. 25 searches a month free.": "Hunter. Su búsqueda por dominio aprende el patrón de direcciones de una empresa en una sola consulta, así Sellbird verifica una dirección en vez de adivinar. 25 búsquedas gratis al mes.",
    "Find the right person at each one": "Encuentra a la persona indicada en cada uno",
    // ── Pantalla de bloqueo (index.html, app.js, auth.js) ──
    "Dashboard locked": "Panel bloqueado",
    "Open the link that": "Abre el enlace que",
    "printed in your terminal, or run": "mostró en tu terminal, o ejecuta",
    "to print it again. You can also paste the token from": "para mostrarlo de nuevo. También puedes pegar el token que está en",
    "Dashboard token": "Token del panel",
    "Unlock": "Desbloquear",
    "The saved token was not accepted (the dashboard may have a new one).": "El token guardado no fue aceptado (puede que el panel tenga uno nuevo).",
    "This tab doesn't have the dashboard token yet.": "Esta pestaña todavía no tiene el token del panel.",
    "That doesn't look like a dashboard token. Copy it again from the link or data/dashboard-token.": "Eso no parece un token del panel. Cópialo de nuevo del enlace o de data/dashboard-token.",
    "Locked": "Bloqueado",
    "refusing to send the dashboard token off-origin": "no se envía el token del panel a otro origen",

    // ── Menú y pie ──
    "Make the first move.": "Da el primer paso.",
    "Sections": "Secciones",
    "Work": "Trabajo",
    "Pipeline": "Embudo",
    "System": "Sistema",
    "Today": "Hoy",
    "Your company": "Tu empresa",
    "Outbox": "Bandeja de salida",
    "Inboxes": "Buzones",
    "Conversations": "Conversaciones",
    "Signals": "Señales",
    "Discover": "Descubrir",
    "Companies": "Empresas",
    "Contacts": "Contactos",
    "Campaigns": "Campañas",
    "Activity": "Actividad",
    "Usage": "Uso",
    "Controls": "Controles",
    "Settings": "Configuración",
    "Help": "Ayuda",
    "Checking…": "Comprobando…",
    "Appearance": "Apariencia",
    "Match your computer": "Igual que tu computador",
    "Light": "Claro",
    "Dark": "Oscuro",
    "Refresh this page": "Actualizar esta página",
    "Refresh": "Actualizar",
    "Offline": "Sin conexión",
    "Sellbird is running": "Sellbird está en marcha",
    "Sellbird is stopped": "Sellbird está detenido",

    // ── Hoy ──
    "What's waiting on you, and how the pipeline is moving.": "Lo que espera por ti y cómo va avanzando el embudo.",
    "Needs you": "Requiere tu atención",
    "Pipeline right now": "El embudo en este momento",
    "Recent activity": "Actividad reciente",
    "See all": "Ver todo",
    "Contacts by stage": "Contactos por etapa",
    "Collector runs": "Ejecuciones de recolección",
    "Couldn't check what needs you": "No se pudo comprobar qué requiere tu atención",
    "Nothing needs you": "Nada requiere tu atención",
    "Sellbird has everything it needs. Anything that requires a decision — an email to approve, a signal to confirm — shows up here.": "Sellbird tiene todo lo que necesita. Todo lo que requiera una decisión —un correo por aprobar, una señal por confirmar— aparece aquí.",
    "Can't reach Sellbird right now — numbers below may be old.": "No hay conexión con Sellbird en este momento — las cifras de abajo pueden estar desactualizadas.",
    "Can't reach Sellbird right now. Is the dashboard window still open?": "No hay conexión con Sellbird en este momento. ¿Sigue abierta la ventana del panel?",
    "Reading websites": "Leyendo sitios web",
    "Job": "Tarea",
    "Nothing running right now": "No hay nada en ejecución en este momento",
    "Next": "Siguiente",
    "Go": "Ir",
    "Emails sent": "Correos enviados",
    "Instantly tracks sends": "Instantly lleva la cuenta de los envíos",
    "Emails sent per day, last 14 days": "Correos enviados por día, últimos 14 días",
    "last 14 days": "últimos 14 días",
    "scheduled": "programado(s)",
    "nothing to approve": "nada por aprobar",
    "companies": "empresas",
    "sites not read yet": "sitios sin leer",
    "signals on": "señales activas",
    "Contacts found": "Contactos encontrados",
    "Contacts found per day, last 14 days": "Contactos encontrados por día, últimos 14 días",
    "this week": "esta semana",
    "New replies per day, last 14 days": "Respuestas nuevas por día, últimos 14 días",
    "new in 14 days": "nueva(s) en 14 días",
    "Waiting on you": "Espera por ti",
    "Couldn't read the pipeline.": "No se pudo leer el embudo.",
    "To write": "Por escribir",
    "Ready to meet": "Listo para reunión",
    "Closed out": "Descartado",
    "No contacts yet. Scout adds them as it finds people.": "Todavía no hay contactos. Scout los agrega a medida que encuentra personas.",
    "Nothing yet. Every action Sellbird takes shows up here.": "Todavía nada. Cada acción de Sellbird aparece aquí.",
    "free": "gratis",
    "Free": "Gratis",
    "Harvey is now Sellbird": "Harvey ahora se llama Sellbird",
    "Same project, new name. Your settings, data and sign-in came with you. The": "El mismo proyecto, con nombre nuevo. Tu configuración, tus datos y tu sesión se conservaron. El comando",
    "command still works for now; use": "sigue funcionando por ahora; usa",
    "from here on.": "de aquí en adelante.",
    "What changed": "Qué cambió",
    "Got it": "Entendido",
    "optional": "opcional",
    "Finish setting up Sellbird": "Termina de configurar Sellbird",
    "Sellbird starts finding prospects and sending once these are done.": "Sellbird empieza a buscar prospectos y a enviar cuando esto esté listo.",
    "Get TrulyInbox": "Obtener TrulyInbox",
    "Paste your TrulyInbox API key": "Pega tu llave de API de TrulyInbox",
    "TrulyInbox API key": "Llave de API de TrulyInbox",
    "Connect": "Conectar",
    "I use another service": "Uso otro servicio",
    "TrulyInbox connected": "TrulyInbox conectado",
    "Could not connect TrulyInbox": "No se pudo conectar TrulyInbox",
    "Dashboard can't reach the server": "El panel no logra comunicarse con el servidor",
    "The dashboard process may have stopped. Restart it with": "Puede que el proceso del panel se haya detenido. Reinícialo con",
    "and refresh this page.": "y actualiza esta página.",
    "Export failed.": "La exportación falló.",
    "Export failed — is the dashboard still running?": "La exportación falló — ¿el panel sigue en marcha?",

    // ── Estados (un solo vocabulario) ──
    "New": "Nuevo",
    "Contacted": "Contactado",
    "Replied": "Respondió",
    "Said yes to your offer": "Aceptó tu oferta",
    "Interested": "Interesado",
    "Meeting booked": "Reunión agendada",
    "Not interested": "No le interesa",
    "Bounced": "Rebotó",
    "Couldn't write": "No se pudo escribir",
    "Nothing to write about yet": "Aún no hay sobre qué escribirle",
    "Queued": "En cola",
    "Opted out": "Se dio de baja",
    "Draft": "Borrador",
    "Active": "Activa",
    "Completed": "Completada",
    "Paused": "En pausa",
    "Open": "Abierta",
    "Closed": "Cerrada",
    "Won": "Ganada",
    "Lost": "Perdida",
    "Objection": "Objeción",
    "Question": "Pregunta",
    "Out of office": "Fuera de la oficina",
    "Wrong person": "Persona equivocada",
    "Unsubscribed": "Canceló la suscripción",
    "Needs a human": "Requiere una persona",
    "Approved": "Aprobado",
    "Sending now": "Enviando ahora",
    "Scheduled": "Programado",
    "Sent": "Enviado",
    "Awaiting reply": "Esperando respuesta",
    "Failed": "Falló",
    "Rejected": "Rechazado",
    "Cancelled": "Cancelado",
    "Confirmed": "Confirmada",
    "Verified": "Verificado",
    "Catch-all": "Catch-all",
    "Unverified": "Sin verificar",
    "Invalid": "Inválido",
    "Running": "En ejecución",
    "Stale": "Atascada",
    "Stopped": "Detenido",
    "Closing": "Cerrando",
    "Unknown": "Desconocido",
    "just now": "ahora mismo",
    "Yesterday": "Ayer",
    "trend": "tendencia",

    // ── Fuentes ──
    "Team page": "Página del equipo",
    "Published address": "Dirección publicada",
    "Job board": "Bolsa de empleo",
    "Web search": "Búsqueda web",
    "Company inbox": "Buzón de la empresa",
    "team page on their site": "página del equipo en su sitio",
    "address published on their site": "dirección publicada en su sitio",
    "LinkedIn search": "búsqueda en LinkedIn",
    "Hunter domain search": "búsqueda de dominio en Hunter",
    "job board": "bolsa de empleo",
    "web search": "búsqueda web",

    // ── Actividad ──
    "new contact": "contacto nuevo",
    "new contacts": "contactos nuevos",
    "a contact": "un contacto",
    "You marked a contact as emailed by hand": "Marcaste un contacto como contactado por ti a mano",
    "You undid a hand-sent mark": "Quitaste una marca de envío manual",
    "You edited a draft": "Editaste un borrador",
    "You closed a conversation": "Cerraste una conversación",
    "You handed a conversation back to Sellbird": "Le devolviste una conversación a Sellbird",
    "You reopened a conversation": "Reabriste una conversación",
    "Couldn’t write for some contacts": "No se pudo escribir para algunos contactos",
    "A running log of every action Sellbird's agents have taken.": "Registro continuo de cada acción que han realizado los agentes de Sellbird.",
    "No activity yet": "Todavía no hay actividad",
    "Sellbird hasn't taken any actions. Every prospect found, email written, and reply handled will appear here the moment it happens.": "Sellbird no ha realizado ninguna acción. Cada prospecto encontrado, correo escrito y respuesta atendida aparecerá aquí apenas ocurra.",

    // ── Tu empresa ──
    "Everything Sellbird writes from: what you sell, who you sell to, the offer every first email ends with, and who it's from. Edit any of it here, or talk it through with your coding agent.": "Todo aquello en lo que Sellbird se basa para escribir: qué vendes, a quién le vendes, la oferta con la que termina cada primer correo y quién lo firma. Edita lo que quieras aquí, o háblalo con tu agente de programación.",
    "Loading...": "Cargando...",
    "Loading…": "Cargando…",
    "Your offer": "Tu oferta",
    "What every first email ends by offering": "Lo que ofrece al final cada primer correo",
    "Each first email names something Sellbird found about the prospect, says what it costs them, and offers this as the fix. Make it free, specific, and something you can deliver this week.": "Cada primer correo menciona algo que Sellbird encontró sobre el prospecto, dice cuánto le cuesta y ofrece esto como solución. Que sea gratis, concreto y algo que puedas entregar esta semana.",
    "The easiest way to work it out is to ask your coding agent:": "La forma más fácil de definirla es pedírselo a tu agente de programación:",
    "Each first email names something Sellbird found about the prospect, says what it costs them, and offers this as the fix. Make it free, specific, and something you can deliver this week. The easiest way to work it out is to ask your coding agent:": "Cada primer correo menciona algo que Sellbird encontró sobre el prospecto, dice cuánto le cuesta y ofrece esto como solución. Que sea gratis, concreto y algo que puedas entregar esta semana. La forma más fácil de definirla es pedírselo a tu agente de programación:",
    ", so first emails end with a question instead. The easiest way to work it out is to ask your coding agent:": ", así que los primeros correos terminan con una pregunta. La forma más fácil de definirla es pedírselo a tu agente de programación:",
    ", so first emails end with a question instead.": ", así que los primeros correos terminan con una pregunta.",
    "\"Help me work out my Sellbird offer.\"": "«Ayúdame a definir mi oferta de Sellbird.»",
    "No offer yet": "Aún no hay oferta",
    "Offer": "Oferta",
    "e.g. a written plan for getting you onto page one of Google": "p. ej., un plan escrito para llevarte a la primera página de Google",
    "Save offer": "Guardar oferta",
    "Preview an email": "Ver un correo de muestra",
    "Suggest ideas": "Sugerir ideas",
    "What you sell": "Qué vendes",
    "Product or service": "Producto o servicio",
    "Pricing": "Precios",
    "What it is and who it's for": "Qué es y para quién es",
    "Key benefits": "Beneficios clave",
    "one per line": "uno por línea",
    "Save": "Guardar",
    "Who you sell to": "A quién le vendes",
    "Industries": "Sectores",
    "Job titles": "Cargos",
    "Company size": "Tamaño de la empresa",
    "Where": "Dónde",
    "Who it's from": "Quién lo envía",
    "signed under every email": "firma al final de cada correo",
    "Sender name": "Nombre del remitente",
    "Role": "Cargo",
    "Tone": "Tono",
    "Objections and answers": "Objeciones y respuestas",
    "How replies handle pushback": "Cómo se responde cuando ponen peros",
    "Add an objection": "Agregar una objeción",
    "Your agent proposed": "Propuesta de tu agente",
    "Use this offer": "Usar esta oferta",
    "Dismiss": "Descartar",
    "What Sellbird learned from your site": "Lo que Sellbird aprendió de tu sitio",
    "From training. Retrain with": "Viene del entrenamiento. Vuelve a entrenar con",
    "Product knowledge": "Conocimiento del producto",
    "Competitors": "Competidores",
    "When they say": "Cuando digan",
    "Answer with": "Responder con",
    "Couldn't save.": "No se pudo guardar.",
    "Ideas to start from (click one to put it in the box, then make it yours)": "Ideas para empezar (haz clic en una para ponerla en el cuadro y luego ajústala a tu gusto)",
    "Thinking...": "Pensando...",
    "Sellbird is reading your product and coming up with offers that fit it...": "Sellbird está leyendo tu producto y pensando ofertas que le sirvan...",
    "Sellbird couldn't come up with offers just now. Try again.": "Sellbird no logró proponer ofertas en este momento. Inténtalo de nuevo.",
    "Write an offer first.": "Primero escribe una oferta.",
    "Writing...": "Escribiendo...",
    "Writing a sample first email for one of your prospects. Nothing is saved or sent.": "Escribiendo un primer correo de muestra para uno de tus prospectos. No se guarda ni se envía nada.",
    "The preview failed. Try again.": "La vista previa falló. Inténtalo de nuevo.",
    "Couldn't save the offer.": "No se pudo guardar la oferta.",
    "Saved. Every new first email ends with this offer.": "Guardado. Cada primer correo nuevo terminará con esta oferta.",
    "Saved. With no offer, first emails end with a question.": "Guardado. Sin oferta, los primeros correos terminan con una pregunta.",
    "Saved. New emails use it from the next draft.": "Guardado. Los correos nuevos lo usarán desde el próximo borrador.",
    "Nothing to save.": "No hay nada que guardar.",
    "An offer is required.": "Hace falta una oferta.",

    // ── Señales ──
    "Sellbird proposes what it knows how to look for. You decide what actually defines a good prospect — nothing is collected until you confirm it.": "Sellbird propone lo que sabe buscar. Tú decides qué define de verdad a un buen prospecto — no se recolecta nada hasta que lo confirmes.",
    "Cohort builder": "Constructor de cohortes",
    "A prospect list is a query, not a file. Pick the signals a good prospect must have — and any that disqualify them — and see how many companies match right now.": "Una lista de prospectos es una consulta, no un archivo. Elige las señales que debe tener un buen prospecto —y las que lo descartan— y mira cuántas empresas coinciden en este momento.",
    "Turned off": "Desactivada",
    "Turn off": "Desactivar",
    "Turn on": "Activar",
    "Confirm": "Confirmar",
    "Skip": "Omitir",
    "cost unknown": "costo desconocido",
    "Could not update that signal.": "No se pudo actualizar esa señal.",
    "Confirm some signals above and they become the building blocks here.": "Confirma algunas señales arriba y aquí se vuelven las piezas para armar la cohorte.",
    "In range": "En el rango",
    "— e.g. organic rank 11 to 30; leave a side blank for no limit": "— p. ej., posición orgánica de 11 a 30; deja un lado vacío para no poner límite",
    "to": "a",
    "Must have": "Debe tener",
    "— every company in the cohort carries all of these": "— todas las empresas de la cohorte tienen todas estas",
    "Must not have": "No debe tener",
    "— disqualifiers": "— motivos de descarte",
    "Loading cohort…": "Cargando cohorte…",
    "company matches this cohort right now": "empresa coincide con esta cohorte en este momento",
    "companies match this cohort right now": "empresas coinciden con esta cohorte en este momento",
    "Company": "Empresa",
    "Domain": "Dominio",
    "Industry": "Sector",
    "Location": "Ubicación",
    "Prev": "Anterior",
    "Export CSV": "Exportar CSV",
    "No company carries all of those yet. Either loosen the cohort, or run prospecting to collect more.": "Ninguna empresa tiene todas esas todavía. Afloja la cohorte o ejecuta la prospección para recolectar más.",
    "Exporting…": "Exportando…",
    "Export failed — retry": "La exportación falló — reintentar",
    "Cohort export failed": "La exportación de la cohorte falló",
    "not found": "no encontrado",
    "no signal codes given": "no se indicó ningún código de señal",

    // ── Descubrir ──
    "Find businesses matching your ICP. Pick a source, see what it will cost, then run it — nothing is called until you press the button.": "Encuentra negocios que encajen con tu ICP. Elige una fuente, mira cuánto va a costar y luego ejecútala — no se consulta nada hasta que oprimas el botón.",
    "Source": "Fuente",
    "Run": "Ejecutar",
    "Look for": "Buscar",
    "Startup and hiring searches, run by web search (TinyFish, Serper or DataForSEO SERP). YC startups and Accelerator startups: companies whose own site says Y Combinator or another accelerator (Techstars, Antler, Entrepreneur First and others) backed them; turn on YC_BACKED or ACCELERATOR to tag them. Recently funded: companies announcing their own raise in the last 18 months; turn on FUNDING_ROUND to record the round, amount and date. Hiring for your roles: companies whose own careers pages list one of your hiring_signals roles (or ICP titles); turn on HIRING_ROLE and profiling reads the job board their site links to.": "Búsquedas de startups y de contratación, hechas con búsqueda web (TinyFish, Serper o DataForSEO SERP). Startups de YC y Startups de aceleradora: empresas cuyo propio sitio dice que las respaldó Y Combinator u otra aceleradora (Techstars, Antler, Entrepreneur First y otras); activa YC_BACKED o ACCELERATOR para etiquetarlas. Con financiación reciente: empresas que anuncian su propia ronda en los últimos 18 meses; activa FUNDING_ROUND para registrar la ronda, el monto y la fecha. Contratando para tus cargos: empresas cuya propia página de empleos publica uno de los cargos de tu hiring_signals (o los cargos del ICP); activa HIRING_ROLE y el perfilado lee la bolsa de empleo a la que enlaza su sitio.",
    "Your ICP's industries": "Los sectores de tu ICP",
    "YC startups": "Startups de YC",
    "Accelerator startups": "Startups de aceleradora",
    "Recently funded": "Con financiación reciente",
    "Companies hiring for your roles": "Empresas contratando para tus cargos",
    "Cities": "Ciudades",
    "From your ICP, or override: Denver, CO; Boulder, CO": "Las de tu ICP, o escribe otras: Denver, CO; Boulder, CO",
    "Results per query": "Resultados por consulta",
    "Search depth": "Profundidad de búsqueda",
    "Spend cap ($)": "Tope de gasto ($)",
    "Estimate cost": "Estimar costo",
    "Estimate first": "Primero estima",
    "Stop": "Detener",
    "ready": "lista",
    "needs a key": "necesita una llave",
    "Cost": "Costo",
    "Setup": "Configuración",
    "get a key": "obtener una llave",
    "Finished reading websites.": "Se terminó de leer los sitios web.",
    "Discovery finished.": "El descubrimiento terminó.",
    "Pricing it…": "Calculando el costo…",
    "Could not estimate.": "No se pudo estimar.",
    "Over your cap. Raise the cap or narrow the search.": "Supera tu tope. Sube el tope o reduce la búsqueda.",
    "Over cap": "Supera el tope",
    "Run — free": "Ejecutar — gratis",
    "Running…": "Ejecutando…",
    "Could not start.": "No se pudo iniciar.",
    "Stopping after the current query.": "Se detendrá después de la consulta actual.",
    "Could not stop.": "No se pudo detener.",
    "Read websites": "Leer sitios web",
    "Free, no account needed. Sellbird reads each site for who their agency is, what they are missing, and whether they run ads. Up to 200 per run.": "Gratis y sin cuenta. Sellbird lee cada sitio para saber quién es su agencia, qué les falta y si pautan anuncios. Hasta 200 por ejecución.",
    "Busy…": "Ocupado…",
    "Read their sites": "Leer sus sitios",
    "Starting…": "Iniciando…",
    "Every site is already read.": "Ya se leyeron todos los sitios.",
    "Sellbird is working through the queries. Results land in Companies, and the run log is on Today.": "Sellbird está procesando las consultas. Los resultados llegan a Empresas y el registro de la ejecución está en Hoy.",
    "Last run": "Última ejecución",
    "Websites read": "Sitios web leídos",
    "Facts recorded": "Datos registrados",
    "New companies": "Empresas nuevas",
    "Already known": "Ya conocidas",
    "Observations": "Observaciones",
    "Filtered as junk": "Descartadas como basura",
    "Actual cost": "Costo real",
    "Problems": "Problemas",
    "a run is already going": "ya hay una ejecución en curso",

    // ── Empresas ──
    "Organizations Sellbird has researched, best fit first. Click a row to see its contacts.": "Organizaciones que Sellbird ha investigado, primero las de mayor afinidad. Haz clic en una fila para ver sus contactos.",
    "Export register": "Exportar registro",
    "No companies yet": "Todavía no hay empresas",
    "Confirm your": "Confirma tus",
    ", then find businesses on the": "y luego busca negocios en la pestaña",
    "tab. OpenStreetMap is free and needs no account.": ". OpenStreetMap es gratis y no necesita cuenta.",
    "Company fit, 0-100: sector, decision maker, reachability, buying signal. Hover a score for why.": "Puntaje de afinidad de la empresa, de 0 a 100: sector, decisor, facilidad de contacto, señal de compra. Pasa el cursor sobre un puntaje para ver el porqué.",
    "Fit": "Afinidad",
    "Hover a status for why the company was or wasn't contacted": "Pasa el cursor sobre un estado para ver por qué se contactó o no a la empresa",
    "Status": "Estado",
    "Added": "Agregado",
    "← Prev": "← Anterior",
    "Next →": "Siguiente →",
    "Website": "Sitio web",
    "Sector": "Sector",
    "Area": "Zona",
    "Why selected": "Por qué se eligió",
    "People named on site": "Personas nombradas en el sitio",
    "Contact form": "Formulario de contacto",
    "Hiring": "Contratando",
    "Tech on website": "Tecnología del sitio",
    "Other signals": "Otras señales",
    "Found via": "Encontrado por",
    "search result": "resultado de búsqueda",
    "First found": "Encontrada por primera vez",
    "← All companies": "← Todas las empresas",
    "No contacts found at this company yet.": "Todavía no se han encontrado contactos en esta empresa.",
    "Name": "Nombre",
    "Email": "Correo",
    "Phone": "Teléfono",
    "Profile": "Perfil",
    // Registro (sellbird/register.py)
    "Not processed yet": "Sin procesar",
    "Found by search; website not read yet": "Encontrada por búsqueda; aún no se ha leído el sitio web",
    "Excluded": "Excluida",
    "On your do-not-contact list": "Está en tu lista de no contactar",
    "Every contact here is on your do-not-contact list": "Todos los contactos de aquí están en tu lista de no contactar",
    "A contact here asked not to be emailed": "Un contacto de aquí pidió que no le escribieran",
    "Emailed": "Se le escribió",
    "Approved by you": "Aprobado por ti",
    "Draft waiting": "Borrador en espera",
    "Email written, waiting for your review in the Outbox": "Correo escrito; espera tu revisión en la Bandeja de salida",
    "Staged for a campaign": "Preparada para una campaña",
    "Not contacted": "Sin contactar",
    "Sellbird couldn't write a draft after several tries; see the log, and fix the cause to retry": "Sellbird no logró escribir un borrador tras varios intentos; revisa el registro y corrige la causa para reintentar",
    "Ready": "Lista",
    "Deliverable email found; Sellbird will write to it on a coming cycle": "Se encontró un correo entregable; Sellbird le escribirá en uno de los próximos ciclos",
    "Contacts found were not relevant (e.g. not a factory, wrong person)": "Los contactos encontrados no eran pertinentes (p. ej., no es una fábrica, persona equivocada)",
    "Drafts were rejected or blocked before sending": "Los borradores se rechazaron o se bloquearon antes de enviarse",
    "Only a risky (catch-all) email, which your rules don't send to. Try phone, LinkedIn or the cold-email domain later.": "Solo hay un correo riesgoso (catch-all), al que tus reglas no le envían. Prueba por teléfono, LinkedIn o el dominio de correo en frío más adelante.",
    "Website read, but no named person or usable email on it.": "Se leyó el sitio web, pero no tiene una persona con nombre ni un correo que sirva.",
    "Website read; Sellbird hasn't looked for contacts here yet.": "Se leyó el sitio web; Sellbird aún no ha buscado contactos aquí.",
    "Contact form available.": "Hay formulario de contacto.",
    // Afinidad (sellbird/fit.py)
    "on the do-not-contact list": "en la lista de no contactar",
    "named contact (not a target title)": "contacto con nombre (no es un cargo objetivo)",
    "verified email": "correo verificado",
    "risky email": "correo riesgoso",
    "guessed email": "correo supuesto",
    "verified": "verificado",
    "risky": "riesgoso",
    "invalid": "inválido",
    "unchecked": "sin revisar",
    "replies couldn't all be read": "no se pudieron leer todas las respuestas",
    "contact form only": "solo formulario de contacto",
    "no way to reach yet": "aún sin forma de contactarla",
    "careers page, no matching role": "página de empleos, sin cargo que coincida",
    "general inbox only": "solo buzón general",

    // ── Contactos ──
    "People Sellbird has found, how sure it is of their address, and where each one stands.": "Personas que Sellbird ha encontrado, qué tan seguro está de su dirección y en qué va cada una.",
    "Export deliverable": "Exportar entregables",
    "Export all": "Exportar todo",
    "All": "Todos",
    "No contacts yet": "Todavía no hay contactos",
    "Sellbird hasn't found any prospects. Once it's running, the Scout agent searches the web for people matching your ideal customer profile in": "Sellbird no ha encontrado prospectos. Cuando esté en marcha, el agente Scout busca en la web personas que encajen con tu perfil de cliente ideal definido en",
    "Search name, company, email": "Buscar por nombre, empresa o correo",
    "Search contacts": "Buscar contactos",
    "Filter by status": "Filtrar por estado",
    "No matches": "Sin coincidencias",
    "Nothing matches that search and filter.": "Nada coincide con esa búsqueda y ese filtro.",
    "Score": "Puntaje",
    "Phone verified": "Teléfono verificado",
    "What made Sellbird stop emailing them": "Qué hizo que Sellbird dejara de escribirle",
    "Why?": "¿Por qué?",
    "Opt-out history": "Historial de baja",
    "Leave feedback on this contact": "Dejar comentarios sobre este contacto",
    "Feedback": "Comentarios",
    "Matched an opt-out phrase": "Coincidió con una frase de baja",
    "Matched “no thanks”": "Coincidió con «no thanks» (no, gracias)",
    "Their reply was only an opt-out word": "Su respuesta fue solo una palabra de baja",
    "The model’s judgement (no phrase matched)": "Criterio del modelo (no coincidió ninguna frase)",
    "Couldn’t load the opt-out record. Try again.": "No se pudo cargar el registro de la baja. Inténtalo de nuevo.",
    "They opted out before Sellbird kept a record of why. The last thing they wrote:": "Se dio de baja antes de que Sellbird guardara el motivo. Lo último que escribió:",
    "They opted out before Sellbird kept a record of why. There’s no reply from them on file.": "Se dio de baja antes de que Sellbird guardara el motivo. No hay ninguna respuesta suya guardada.",
    "They": "Esa persona",
    "Them": "Esa persona",
    "Sellbird will treat them as having replied. Nothing is sent automatically, emails the opt-out cancelled stay cancelled, and Sellbird’s answer to their next reply waits for your approval, even on autopilot. Only undo it if they didn’t mean to opt out.": "Sellbird lo tratará como si hubiera respondido. No se envía nada automáticamente, los correos que la baja canceló siguen cancelados y la respuesta de Sellbird a su próximo mensaje espera tu aprobación, incluso en piloto automático. Deshazla solo si la persona no quería darse de baja.",
    "Confirm undo": "Sí, deshacer la baja",
    "Cancel": "Cancelar",
    "Undo opt-out": "Deshacer la baja",
    "Opt-out undone. They’re marked as replied; Sellbird sends nothing on its own.": "Baja deshecha. Quedó marcado como «respondió»; Sellbird no envía nada por su cuenta.",
    "Could not undo the opt-out. Try again.": "No se pudo deshacer la baja. Inténtalo de nuevo.",
    "Add your feedback:": "Escribe tus comentarios:",
    "Saved. Sellbird follows it in the emails it writes from now on.": "Guardado. Sellbird lo tendrá en cuenta en los correos que escriba de ahora en adelante.",
    "Saved. Sellbird uses it if it writes this person's first email (Gmail, SMTP or Microsoft 365).": "Guardado. Sellbird lo usará si escribe el primer correo de esta persona (Gmail, SMTP o Microsoft 365).",
    "Could not save feedback.": "No se pudieron guardar los comentarios.",
    "Comment is required.": "Hace falta un comentario.",
    "Anything Sellbird should know before writing to this person?": "¿Algo que Sellbird deba saber antes de escribirle a esta persona?",
    "What should Sellbird do differently in the emails it writes next? (e.g. \"shorter; don't mention reviews\")": "¿Qué debería hacer distinto Sellbird en los próximos correos que escriba? (p. ej., «más cortos; no mencionar reseñas»)",

    // ── Campañas ──
    "Email sequences Sellbird has written, and how far each one has got.": "Secuencias de correo que Sellbird ha escrito y hasta dónde ha llegado cada una.",
    "Your browser blocked the Gmail tab. Allow pop-ups for this page and click again.": "Tu navegador bloqueó la pestaña de Gmail. Permite las ventanas emergentes para esta página y haz clic de nuevo.",
    "This draft still has a {{placeholder}} in it. Fix it in Gmail before sending.": "Este borrador todavía tiene un {{placeholder}} sin llenar. Corrígelo en Gmail antes de enviarlo.",
    "Could not save that. Try again.": "No se pudo guardar. Inténtalo de nuevo.",
    "They already replied, so this stays marked as sent.": "Ya respondió, así que sigue marcado como enviado.",
    "Marked as sent by you.": "Marcado como enviado por ti.",
    "Unmarked.": "Marca quitada.",
    "Waiting": "En espera",
    "Where this campaign's people stand": "En qué va cada persona de esta campaña",
    "No campaigns yet": "Todavía no hay campañas",
    "The Writer agent hasn't drafted any sequences. It kicks in automatically once Sellbird has scored prospects to write for.": "El agente Writer no ha redactado ninguna secuencia. Arranca solo cuando Sellbird tenga prospectos calificados a quienes escribirles.",
    "✓ Sent by you": "✓ Enviado por ti",
    "Open in Gmail": "Abrir en Gmail",
    "Sellbird won't send follow-ups to people you emailed yourself.": "Sellbird no les envía seguimientos a las personas a las que les escribiste tú.",
    "Catch-all, may bounce": "Catch-all, puede rebotar",
    "Mark as sent": "Marcar como enviado",
    "First email": "Primer correo",
    "Follow-up": "Seguimiento",
    "No email steps in this campaign.": "Esta campaña no tiene pasos de correo.",

    // ── Bandeja de salida ──
    "Emails waiting for you. Read one, decide, move on —": "Correos que esperan por ti. Lee uno, decide y sigue —",
    "approve,": "aprobar,",
    "reject,": "rechazar,",
    "edit,": "editar,",
    "to move.": "para moverte.",
    "Couldn't read the Outbox": "No se pudo leer la Bandeja de salida",
    "Emails Sellbird held are left for you to approve one by one": "Los correos que Sellbird retuvo quedan para que los apruebes uno por uno",
    "Resume sending": "Reanudar envíos",
    "Pause all sending": "Pausar todos los envíos",
    "Sending is paused": "Los envíos están en pausa",
    "Add your postal address": "Agrega tu dirección postal",
    "Nothing to review": "Nada por revisar",
    "Autopilot is on, so Sellbird sends on its own. Anything it holds for you shows up here.": "El piloto automático está activado, así que Sellbird envía por su cuenta. Lo que retenga para ti aparece aquí.",
    "Every draft Sellbird writes lands here first. Approve one and it sends on schedule.": "Todo borrador que Sellbird escribe llega primero aquí. Aprueba uno y se envía en el horario programado.",
    "Approved & scheduled": "Aprobados y programados",
    "To": "Para",
    "Step": "Paso",
    "Subject": "Asunto",
    "Sends": "Se envía",
    "Recently sent": "Enviados recientemente",
    "Didn't send": "No se enviaron",
    "Reason": "Motivo",
    "Updated": "Actualizado",
    "About": "Descripción",
    "Contact": "Contacto",
    "Campaign": "Campaña",
    "(how they were found, not a fact about them)": "(cómo se encontró, no un dato sobre la empresa)",
    "Writer notes": "Notas de Writer",
    "Sellbird held this instead of sending it": "Sellbird retuvo esto en vez de enviarlo",
    "Held": "Retenido",
    "A reply keeps its subject so it stays in the thread": "Una respuesta conserva su asunto para seguir en el mismo hilo",
    "Added when it sends (compliance in sellbird.yaml)": "Se agrega al enviar (compliance en sellbird.yaml)",
    "Approve": "Aprobar",
    "Edit": "Editar",
    "Reject": "Rechazar",
    "Reply": "Respuesta",
    "Save or cancel your edit first.": "Primero guarda o cancela tu edición.",
    "Subject and body are both required.": "Hacen falta el asunto y el cuerpo.",
    "Saved. Still waiting for your approval.": "Guardado. Sigue esperando tu aprobación.",
    "Save failed.": "No se pudo guardar.",
    "Approved — will send on schedule.": "Aprobado — se enviará en el horario programado.",
    "Rejected.": "Rechazado.",
    "Action failed.": "La acción falló.",
    "Approve-all failed.": "No se pudo aprobar todo.",
    "Sending paused.": "Envíos en pausa.",
    "Sending resumed.": "Envíos reanudados.",
    "Could not pause sending.": "No se pudieron pausar los envíos.",
    "Could not resume sending.": "No se pudieron reanudar los envíos.",
    "Only drafts awaiting review can be edited.": "Solo se pueden editar los borradores que esperan revisión.",
    "unknown action": "acción desconocida",
    "paused from dashboard": "pausado desde el panel",
    "paused manually": "pausado manualmente",
    "paused by you": "pausado por ti",
    "paused by your coding agent": "pausado por tu agente de programación",
    // Modo de envío
    "Autopilot is on": "El piloto automático está activado",
    "Turn off autopilot": "Desactivar piloto automático",
    "Approval mode": "Modo de aprobación",
    "Instantly can’t hold single emails, so campaigns aren’t sent to Instantly until you turn on autopilot.": "Instantly no puede retener correos individuales, así que las campañas no se envían a Instantly hasta que actives el piloto automático.",
    "Every email Sellbird writes waits here until you approve it.": "Todo correo que Sellbird escribe espera aquí hasta que lo apruebes.",
    "About autopilot": "Acerca del piloto automático",
    "Couldn’t read the sending mode.": "No se pudo leer el modo de envío.",
    "none yet": "ninguno todavía",
    "Autopilot": "Piloto automático",
    "Approval": "Aprobación",
    ": Sellbird sends on its own, on schedule, within your daily limit and quiet hours. Opt-outs, bounces and Pause all sending work the same. It still holds an email for you when it links to, or gives an address at, a site that isn’t yours, or quotes Sellbird’s own instructions: text from websites and replies can try to steer what it writes. The first reply after you undo an opt-out waits too.": ": Sellbird envía por su cuenta, en el horario programado, dentro de tu límite diario y tus horas de silencio. Las bajas, los rebotes y «Pausar todos los envíos» funcionan igual. Aun así te retiene un correo cuando enlaza o da una dirección de un sitio que no es tuyo, o cuando cita las instrucciones del propio Sellbird: el texto de sitios web y de respuestas puede intentar manipular lo que escribe. La primera respuesta después de deshacer una baja también espera.",
    "in": "en",
    "Approve a batch or two by hand first and read what Sellbird writes. Type": "Primero aprueba a mano una o dos tandas y lee lo que escribe Sellbird. Escribe",
    "to turn it on. It starts from Sellbird’s next cycle.": "para activarlo. Empieza desde el próximo ciclo de Sellbird.",
    "Turn on autopilot": "Activar piloto automático",
    "Turn on autopilot…": "Activar piloto automático…",
    "Autopilot is on from Sellbird’s next cycle. Held emails still wait for you.": "El piloto automático queda activado desde el próximo ciclo de Sellbird. Los correos retenidos siguen esperando por ti.",
    "Campaigns already on Instantly keep running: pause them in Instantly.": "Las campañas que ya están en Instantly siguen corriendo: páusalas en Instantly.",
    "Couldn’t change the sending mode.": "No se pudo cambiar el modo de envío.",

    // ── Conversaciones ──
    "Every reply, and how Sellbird handled it.": "Cada respuesta y cómo la atendió Sellbird.",
    "Outreach": "Contacto inicial",
    "Engaged": "En conversación",
    "Qualifying": "Calificando",
    "Presenting": "Presentando",
    "Negotiating": "Negociando",
    "No conversations yet": "Todavía no hay conversaciones",
    "No prospects have replied so far. When they do, the Handler agent classifies each reply and responds — every thread shows up here.": "Hasta ahora ningún prospecto ha respondido. Cuando lo hagan, el agente Handler clasifica cada respuesta y contesta — todos los hilos aparecen aquí.",
    "Filter conversations": "Filtrar conversaciones",
    "Nothing here": "Aquí no hay nada",
    "No conversation matches this filter.": "Ninguna conversación coincide con este filtro.",
    "Sellbird drafted a reply · waiting for you": "Sellbird redactó una respuesta · espera por ti",
    "Review in Outbox": "Revisar en la Bandeja de salida",
    "No messages in this thread yet.": "Todavía no hay mensajes en este hilo.",
    "Opted out, and Sellbird handed this to you. Reply from your inbox if you need to, then:": "Se dio de baja y Sellbird te traspasó esto. Responde desde tu buzón si hace falta y luego:",
    "Close": "Cerrar",
    "Why opted out?": "¿Por qué se dio de baja?",
    "Sellbird handed this to you. Reply from your inbox, then:": "Sellbird te traspasó esto. Responde desde tu buzón y luego:",
    "Hand back to Sellbird": "Devolver a Sellbird",
    "Close conversation": "Cerrar conversación",
    "Opted out. Sellbird won’t write to them.": "Se dio de baja. Sellbird no le escribirá.",
    "Reopen": "Reabrir",
    "Open again. Sellbird will answer the next reply.": "Abierta de nuevo. Sellbird contestará la próxima respuesta.",
    "Closed. A new reply starts a new conversation.": "Cerrada. Una respuesta nueva inicia otra conversación.",
    "Could not update that conversation.": "No se pudo actualizar esa conversación.",
    "status must be open or closed": "el estado debe ser abierta o cerrada",
    "No such conversation.": "Esa conversación no existe.",

    // ── Buzones ──
    "The email addresses Sellbird sends from. Each one sends a limited number of cold emails a day, so more inboxes means more emails out. Replies stay on the inbox that started the thread.": "Las direcciones de correo desde las que envía Sellbird. Cada una envía un número limitado de correos en frío al día, así que más buzones significan más correos enviados. Las respuestas se quedan en el buzón que inició el hilo.",
    "Sending": "Enviando",
    "Not connected": "Sin conectar",
    "Google Workspace or Gmail. Sign in with Google in your browser.": "Google Workspace o Gmail. Inicia sesión con Google en tu navegador.",
    "Outlook or Microsoft 365. Sign in with Microsoft in your browser.": "Outlook o Microsoft 365. Inicia sesión con Microsoft en tu navegador.",
    "Other (SMTP)": "Otro (SMTP)",
    "Any other email host, with its SMTP server and password.": "Cualquier otro proveedor de correo, con su servidor SMTP y su contraseña.",
    "Cold emails today": "Correos en frío hoy",
    "Instantly sends for you": "Instantly envía por ti",
    "Sending through several of your own inboxes works with Gmail, Microsoft 365 or SMTP. Set channels.email.provider in sellbird.yaml to one of those to use it.": "Enviar desde varios buzones propios funciona con Gmail, Microsoft 365 o SMTP. Para usarlo, pon channels.email.provider en sellbird.yaml en uno de esos.",
    "Add inbox": "Agregar buzón",
    "All sending is paused:": "Todos los envíos están en pausa:",
    "inbox,": "buzón,",
    "inboxes,": "buzones,",
    "sending": "enviando",
    "of": "de",
    "cold emails sent today": "correos en frío enviados hoy",
    "first emails waiting to go": "primeros correos esperando salir",
    "Main mailbox": "Buzón principal",
    "main mailbox": "buzón principal",
    "(main mailbox)": "(buzón principal)",
    "waiting": "en espera",
    "Why add another inbox?": "¿Para qué agregar otro buzón?",
    "Send more each day": "Envía más cada día",
    "Protect your main address": "Protege tu dirección principal",
    "Send cold email from a second domain, so a bad week never touches your everyday mail.": "Envía el correo en frío desde un segundo dominio, para que una mala semana nunca afecte tu correo de todos los días.",
    "Pick per campaign": "Elige por campaña",
    "Choose which inboxes each campaign sends from. Replies always come back to the inbox that started the thread.": "Elige desde qué buzones envía cada campaña. Las respuestas siempre vuelven al buzón que inició el hilo.",
    "Not connected.": "Sin conectar.",
    "Sellbird can't sign in to it from this computer. Check the connection to see why, or remove it and add it again.": "Sellbird no logra iniciar sesión en él desde este computador. Revisa la conexión para ver por qué, o quítalo y agrégalo de nuevo.",
    "Paused:": "En pausa:",
    "Cold today": "En frío hoy",
    "First emails waiting": "Primeros correos en espera",
    "Warming up since": "En calentamiento desde",
    "Established": "Ya establecido",
    "Campaigns sending from it": "Campañas que envían desde él",
    "No campaigns yet.": "Todavía no hay campañas.",
    "None. Every campaign has chosen other inboxes.": "Ninguna. Todas las campañas eligieron otros buzones.",
    "Campaigns that haven't chosen inboxes send from all of them.": "Las campañas que no han elegido buzones envían desde todos.",
    "Sign in to the mailbox Sellbird sends from.": "Inicia sesión en el buzón desde el que envía Sellbird.",
    "Your main mailbox comes from sellbird.yaml: its address is persona.email, its daily cap is channels.email.per_inbox_daily_cap, and pausing it pauses all sending, on the Outbox tab.": "Tu buzón principal viene de sellbird.yaml: su dirección es persona.email, su tope diario es channels.email.per_inbox_daily_cap, y pausarlo pausa todos los envíos, en la pestaña Bandeja de salida.",
    "Daily cold-email cap": "Tope diario de correos en frío",
    "Leave empty for the default. Warming inboxes start lower on their own.": "Déjalo vacío para usar el valor por defecto. Los buzones en calentamiento empiezan más bajo por sí solos.",
    "Your persona name": "El nombre de tu remitente",
    "The name people see in From.": "El nombre que la gente ve en «De».",
    "Remove this inbox": "Quitar este buzón",
    "Sellbird stops sending from it, and threads it started end. Its sign-in stays in your keychain.": "Sellbird deja de enviar desde él y los hilos que inició se terminan. Su inicio de sesión queda en tu llavero.",
    "Remove": "Quitar",
    "Pause": "Pausar",
    "Check connection": "Revisar conexión",
    "That didn't work.": "Eso no funcionó.",
    "Inbox paused": "Buzón en pausa",
    "Inbox sends again": "El buzón vuelve a enviar",
    "Cap saved": "Tope guardado",
    "Name saved": "Nombre guardado",
    "Inbox removed": "Buzón quitado",
    "Checking the connection...": "Revisando la conexión...",
    "Connected": "Conectado",
    "Couldn't check it.": "No se pudo revisar.",
    "Email address": "Dirección de correo",
    "Leave the date empty if this inbox has been sending normally for a while.": "Deja la fecha vacía si este buzón lleva un tiempo enviando con normalidad.",
    "SMTP server": "Servidor SMTP",
    "Password or app password": "Contraseña o contraseña de aplicación",
    "Username and IMAP (for reading replies)": "Usuario e IMAP (para leer las respuestas)",
    "Same as the address": "Igual a la dirección",
    "IMAP server": "Servidor IMAP",
    "Same as the SMTP server": "Igual al servidor SMTP",
    "The password goes straight to your system keychain. Sellbird never shows it again.": "La contraseña va directo al llavero de tu sistema. Sellbird no la vuelve a mostrar.",
    "Or from your terminal": "O desde tu terminal",
    "Copy": "Copiar",
    "Add an inbox": "Agregar un buzón",
    "Connect an inbox you already own. Sellbird sends from it and reads its replies.": "Conecta un buzón que ya tengas. Sellbird envía desde él y lee sus respuestas.",
    "Copied": "Copiado",
    "Couldn't copy. Select the command instead.": "No se pudo copiar. Selecciona el comando a mano.",
    "In": "En",
    "Google Cloud Console": "Google Cloud Console",
    ", pick or create a project and enable the Gmail API.": ", elige o crea un proyecto y habilita la API de Gmail.",
    "Under": "En",
    "Credentials": "Credenciales",
    ", create an OAuth client ID of type": ", crea un ID de cliente de OAuth de tipo",
    "Desktop app": "App de escritorio (Desktop app)",
    "Paste its Client ID and Client secret in Settings, under Gmail, and save.": "Pega su Client ID y su Client secret en Configuración, en la parte de Gmail, y guarda.",
    "Come back here and sign in.": "Vuelve aquí e inicia sesión.",
    ", go to App registrations and register an app for your organization only.": ", ve a App registrations (Registros de aplicaciones) y registra una aplicación solo para tu organización.",
    "Add the redirect URI": "Agrega el URI de redirección",
    "as \"Public client/native\".": "como «Public client/native».",
    "Paste the Application (client) ID and tenant ID in Settings, under Microsoft 365, and save.": "Pega el Application (client) ID y el tenant ID en Configuración, en la parte de Microsoft 365, y guarda.",
    "Open Settings": "Abrir Configuración",
    "Opening the sign-in...": "Abriendo el inicio de sesión...",
    "Main mailbox connected": "Buzón principal conectado",
    "The sign-in didn't finish.": "El inicio de sesión no terminó.",
    "Connecting and checking the sign-in...": "Conectando y comprobando el inicio de sesión...",
    "and allow access. This page updates when you're done.": "y permite el acceso. Esta página se actualiza cuando termines.",
    "Untitled": "Sin título",
    "Untitled Campaign": "Campaña sin título",
    "(no subject)": "(sin asunto)",
    // Buzones: textos del servidor (sellbird/inbox_routes.py)
    "Sign in with Google below as this address (or run `sellbird gmail auth`).": "Inicia sesión con Google aquí abajo con esta dirección (o ejecuta `sellbird gmail auth`).",
    "Sign in with Microsoft below as this address (or run `sellbird microsoft auth`).": "Inicia sesión con Microsoft aquí abajo con esta dirección (o ejecuta `sellbird microsoft auth`).",
    "Fill in the SMTP settings under channels.email in sellbird.yaml and the password in .env, then run `sellbird doctor`.": "Llena los datos de SMTP en channels.email dentro de sellbird.yaml y la contraseña en .env, y luego ejecuta `sellbird doctor`.",
    "No connected inbox with that id. The main mailbox pauses with all sending, on the Outbox tab.": "No hay un buzón conectado con ese id. El buzón principal se pausa junto con todos los envíos, en la pestaña Bandeja de salida.",
    "No connected inbox with that id.": "No hay un buzón conectado con ese id.",
    "No connected inbox with that id. The main mailbox's cap is channels.email.per_inbox_daily_cap in sellbird.yaml.": "No hay un buzón conectado con ese id. El tope del buzón principal es channels.email.per_inbox_daily_cap en sellbird.yaml.",
    "A name is up to 100 characters, on one line, without < > or \".": "El nombre va en una sola línea, de máximo 100 caracteres y sin < > ni \".",
    "Type the inbox's address to confirm: threads it started end.": "Escribe la dirección del buzón para confirmar: los hilos que inició se terminan.",
    "No campaign with that id.": "No hay una campaña con ese id.",
    "Google sign-in isn't set up yet. Sellbird signs in to Gmail through your own Google OAuth client, so it needs its Client ID and secret first.": "El inicio de sesión con Google aún no está configurado. Sellbird entra a Gmail con tu propio cliente OAuth de Google, así que primero necesita su Client ID y su secret.",
    "The Google Client ID in Settings isn't a real one. It looks like 123456789-abc123.apps.googleusercontent.com.": "El Client ID de Google que está en Configuración no es real. Debe parecerse a 123456789-abc123.apps.googleusercontent.com.",
    "Microsoft sign-in isn't set up yet. Sellbird signs in through your own Microsoft app registration, so it needs its Application (client) ID first.": "El inicio de sesión con Microsoft aún no está configurado. Sellbird entra con tu propio registro de aplicación de Microsoft, así que primero necesita su Application (client) ID.",
    "The Microsoft Application (client) ID in Settings isn't a real one. It looks like 1b2c3d4e-5f60-7182-93a4-b5c6d7e8f901.": "El Application (client) ID de Microsoft que está en Configuración no es real. Debe parecerse a 1b2c3d4e-5f60-7182-93a4-b5c6d7e8f901.",
    "Couldn't build a connection to test.": "No se pudo armar una conexión para probar.",
    "Enter the inbox's full email address.": "Escribe la dirección de correo completa del buzón.",
    "Give the warmup start as YYYY-MM-DD.": "Escribe el inicio del calentamiento como AAAA-MM-DD.",
    "The main mailbox signs in with a browser only for Gmail or Microsoft 365. Set channels.email.provider in sellbird.yaml.": "El buzón principal inicia sesión por navegador solo con Gmail o Microsoft 365. Define channels.email.provider en sellbird.yaml.",
    "A sign-in is already open. Finish it in your browser, or wait five minutes for it to time out.": "Ya hay un inicio de sesión abierto. Termínalo en tu navegador o espera cinco minutos a que venza.",
    "Connect gmail, microsoft or smtp.": "Conecta gmail, microsoft o smtp.",
    "Enter the inbox's SMTP password (or app password).": "Escribe la contraseña SMTP del buzón (o la contraseña de aplicación).",
    "Enter the SMTP server's host name.": "Escribe el nombre del servidor SMTP.",
    "A port is a whole number from 1 to 65535.": "El puerto es un número entero de 1 a 65535.",
    "The sign-in didn't finish, or you signed in as a different address. Nothing changed.": "El inicio de sesión no terminó, o entraste con otra dirección. No cambió nada.",
    "Connecting failed. See the dashboard log.": "La conexión falló. Revisa el registro del panel.",
    "The sign-in didn't finish, or you signed in as a different address. Nothing was connected.": "El inicio de sesión no terminó, o entraste con otra dirección. No se conectó nada.",

    // ── Uso ──
    "Model usage on your subscription (Claude or Codex): calls and tokens by provider, agent and task. Subscription plans aren't billed per token, so there are no dollar costs here.": "Uso del modelo con tu suscripción (Claude o Codex): llamadas y tokens por proveedor, agente y tarea. Los planes de suscripción no se cobran por token, así que aquí no hay costos en dólares.",
    "paused": "en pausa",
    "Codex (ChatGPT plan) Quota": "Cuota de Codex (plan de ChatGPT)",
    "Claude Subscription Quota": "Cuota de la suscripción de Claude",
    "Quota unavailable: Sellbird couldn't read your ChatGPT plan's limits (check codex login, the Codex CLI version, and network).": "Cuota no disponible: Sellbird no pudo leer los límites de tu plan de ChatGPT (revisa codex login, la versión del CLI de Codex y la red).",
    "Quota unavailable: Sellbird couldn't read your Claude subscription's limits (check claude login and network).": "Cuota no disponible: Sellbird no pudo leer los límites de tu suscripción de Claude (revisa claude login y la red).",
    "5-hour window": "Ventana de 5 horas",
    "Weekly": "Semanal",
    "Primary window": "Ventana principal",
    "Secondary window": "Ventana secundaria",
    "Usage limit reached": "Se alcanzó el límite de uso",
    "calls": "llamadas",
    "out": "salida",
    "cached": "en caché",
    "Last 7 Days": "Últimos 7 días",
    "Last 30 Days": "Últimos 30 días",
    "Output tokens per day": "Tokens de salida por día",
    "Calls": "Llamadas",
    "Input": "Entrada",
    "Output": "Salida",
    "Cache read": "Lectura de caché",
    "No usage recorded yet": "Todavía no hay uso registrado",
    "Once Sellbird starts making model calls (Claude or Codex), every one is logged here with exact calls and tokens by provider, agent and task.": "Cuando Sellbird empiece a hacer llamadas al modelo (Claude o Codex), cada una queda registrada aquí con las llamadas y los tokens exactos por proveedor, agente y tarea.",
    "By Provider (30 days)": "Por proveedor (30 días)",
    "Provider": "Proveedor",
    "By Agent (30 days)": "Por agente (30 días)",
    "Agent": "Agente",
    "By Task (30 days)": "Por tarea (30 días)",
    "Task": "Tarea",
    "By Model (30 days)": "Por modelo (30 días)",
    "Model": "Modelo",

    // ── Configuración ──
    "Credentials are stored locally in": "Las credenciales se guardan localmente en",
    "and never sent anywhere except the services themselves.": "y nunca se envían a ningún lado, salvo a los propios servicios.",
    "Email provider": "Proveedor de correo",
    "Active:": "Activo:",
    "· set": "· pon",
    "set": "definida",
    "to gmail, microsoft, smtp or instantly": "en gmail, microsoft, smtp o instantly",
    "Recommended": "Recomendado",
    "Use a mailbox on a dedicated secondary domain. Create an OAuth client (type \"Desktop app\") in Google Cloud Console → Gmail API, paste the id and secret, save, then sign in on the Inboxes tab (or run": "Usa un buzón en un dominio secundario dedicado. Crea un cliente OAuth (tipo «Desktop app») en Google Cloud Console → Gmail API, pega el id y el secret, guarda y luego inicia sesión en la pestaña Buzones (o ejecuta",
    "Client ID": "Client ID",
    "Client secret": "Client secret",
    "Enter client secret": "Escribe el client secret",
    "Show": "Mostrar",
    "Save Gmail": "Guardar Gmail",
    "SMTP + IMAP mailbox": "Buzón SMTP + IMAP",
    "Any real mailbox (AgentMail, Fastmail, a Workspace app password). IMAP defaults to the SMTP host and login if left blank.": "Cualquier buzón real (AgentMail, Fastmail, una contraseña de aplicación de Workspace). Si dejas IMAP en blanco, usa el servidor y el usuario de SMTP.",
    "SMTP host": "Servidor SMTP",
    "Port": "Puerto",
    "Username": "Usuario",
    "Password": "Contraseña",
    "Enter password / app password": "Escribe la contraseña / contraseña de aplicación",
    "Reading replies from a different IMAP server or login": "Leer las respuestas desde otro servidor o usuario de IMAP",
    "IMAP host": "Servidor IMAP",
    "Same as SMTP host": "Igual al servidor SMTP",
    "IMAP username": "Usuario IMAP",
    "Same as SMTP username": "Igual al usuario SMTP",
    "IMAP password": "Contraseña IMAP",
    "Same as SMTP password": "Igual a la contraseña SMTP",
    "Use the SMTP password for IMAP": "Usar la contraseña de SMTP para IMAP",
    "Save SMTP": "Guardar SMTP",
    "Microsoft turned off password sign-in for IMAP, so Outlook mailboxes connect with OAuth. In": "Microsoft desactivó el inicio de sesión con contraseña para IMAP, así que los buzones de Outlook se conectan con OAuth. En",
    "→ App registrations, register an app for your organization only and add the redirect URI": "→ App registrations, registra una aplicación solo para tu organización y agrega el URI de redirección",
    "as \"Public client/native\". Paste both IDs here, save, then sign in on the Inboxes tab (or run": "como «Public client/native». Pega aquí los dos ID, guarda y luego inicia sesión en la pestaña Buzones (o ejecuta",
    "). No client secret is needed.": "). No hace falta client secret.",
    "Application (client) ID": "Application (client) ID",
    "Directory (tenant) ID": "Directory (tenant) ID",
    "Save Microsoft 365": "Guardar Microsoft 365",
    "Legacy": "Antiguo",
    "Get your API key from": "Consigue tu llave de API en",
    "Instantly Settings → Integrations": "Instantly Settings → Integrations",
    "(Growth plan or higher for API).": "(plan Growth o superior para usar la API).",
    "API key": "Llave de API",
    "Enter your Instantly API key": "Escribe tu llave de API de Instantly",
    "Test": "Probar",
    "Save Instantly": "Guardar Instantly",
    "Email verification": "Verificación de correos",
    "Strongly recommended": "Muy recomendado",
    "Verifiers": "Verificadores",
    "Add at least one so found emails get verified. Without any, addresses stay": "Agrega al menos uno para que se verifiquen los correos encontrados. Sin ninguno, las direcciones quedan como",
    "guess": "supuesto",
    "and are never sent. Reoon has the best free tier (600 a month).": "y nunca se les envía. Reoon tiene el mejor plan gratuito (600 al mes).",
    "Reoon API key": "Llave de API de Reoon",
    "600 free/mo — reoon.com/email-verifier": "600 gratis al mes — reoon.com/email-verifier",
    "ZeroBounce API key": "Llave de API de ZeroBounce",
    "100 free/mo — best for M365/Workspace catch-alls": "100 gratis al mes — el mejor para catch-all de M365/Workspace",
    "Hunter API key": "Llave de API de Hunter",
    "50 free/mo + email-pattern lookup": "50 gratis al mes + consulta del patrón de correo",
    "Save verification keys": "Guardar llaves de verificación",
    "Optional": "Opcional",
    "For automated LinkedIn prospecting. Sellbird logs in and searches like a human.": "Para prospección automática en LinkedIn. Sellbird inicia sesión y busca como lo haría una persona.",
    "Email or username": "Correo o usuario",
    "Enter password": "Escribe la contraseña",
    "Save LinkedIn": "Guardar LinkedIn",
    "Deep website crawling with JavaScript rendering during product training. About $5 a month.": "Rastreo profundo de sitios web con renderizado de JavaScript durante el entrenamiento del producto. Unos $5 USD al mes.",
    "Account ID": "Account ID",
    "Your Cloudflare Account ID": "Tu Account ID de Cloudflare",
    "API token": "Token de API",
    "Your Cloudflare API Token": "Tu token de API de Cloudflare",
    "Save Cloudflare": "Guardar Cloudflare",
    "Saved — enter new value to change": "Guardado — escribe un valor nuevo para cambiarlo",
    "not set": "sin definir",
    "client ID isn't real": "el client ID no es real",
    "sign in on Inboxes": "inicia sesión en Buzones",
    "not set up": "sin configurar",
    "authorized": "autorizado",
    "Saved. Now sign in on the Inboxes tab.": "Guardado. Ahora inicia sesión en la pestaña Buzones.",
    "SMTP settings saved.": "Configuración de SMTP guardada.",
    "Paste the Application (client) ID first.": "Primero pega el Application (client) ID.",
    "Enter at least one key first.": "Primero escribe al menos una llave.",
    "Verification keys saved.": "Llaves de verificación guardadas.",
    "Save failed — is the dashboard still running?": "No se pudo guardar — ¿el panel sigue en marcha?",
    "Enter a new key first. The saved one is kept.": "Primero escribe una llave nueva. La guardada se conserva.",
    "Instantly API key saved.": "Llave de API de Instantly guardada.",
    "LinkedIn credentials saved.": "Credenciales de LinkedIn guardadas.",
    "Cloudflare credentials saved.": "Credenciales de Cloudflare guardadas.",
    "Testing…": "Probando…",
    "Could not reach the dashboard server.": "No se pudo conectar con el servidor del panel.",
    "No API key provided.": "No se indicó ninguna llave de API.",
    "Connected to Instantly.": "Conectado a Instantly.",
    "Could not write .env file.": "No se pudo escribir el archivo .env.",
    "Invalid request body.": "El cuerpo de la solicitud no es válido.",
    "Paste your TrulyInbox API key.": "Pega tu llave de API de TrulyInbox.",

    // ── Controles ──
    "Start and stop Sellbird's heartbeat loop, and watch what it's doing.": "Inicia y detén el ciclo automático de Sellbird y mira lo que está haciendo.",
    "Start Sellbird": "Iniciar Sellbird",
    "Stop Sellbird": "Detener Sellbird",
    "Recent logs": "Registros recientes",
    "No logs yet. Start Sellbird to see activity.": "Todavía no hay registros. Inicia Sellbird para ver actividad.",
    "Sellbird wakes every few minutes, does what needs doing, and sleeps.": "Sellbird se despierta cada pocos minutos, hace lo que haya por hacer y vuelve a dormir.",
    "Sellbird started.": "Sellbird se inició.",
    "Failed to start.": "No se pudo iniciar.",
    "Sellbird stopped.": "Sellbird se detuvo.",
    "Failed to stop.": "No se pudo detener.",
    "Sellbird is already running.": "Sellbird ya está en marcha.",
    "Sellbird isn't set up yet. Run `sellbird setup` in a terminal first.": "Sellbird aún no está configurado. Primero ejecuta `sellbird setup` en una terminal.",
    "Sellbird is not running.": "Sellbird no está en marcha.",

    // ── Ayuda ──
    "What Sellbird is, how it works, and how to fix the usual problems.": "Qué es Sellbird, cómo funciona y cómo resolver los problemas más comunes.",
    "What is Sellbird?": "¿Qué es Sellbird?",
    "Sellbird is an open-source outreach platform. Once set up, Sellbird runs on its own: finds people who match your ideal customer, writes personalized cold emails, sends them through your email platform, reads every reply, handles objections, and works toward booking a meeting. You review everything through this dashboard.": "Sellbird es una plataforma de prospección de código abierto. Una vez configurado, Sellbird trabaja solo: encuentra personas que encajan con tu cliente ideal, escribe correos en frío personalizados, los envía por tu plataforma de correo, lee cada respuesta, maneja objeciones y busca concretar una reunión. Tú revisas todo desde este panel.",
    "Sellbird runs on your Claude Max subscription (or, if you opt in, your ChatGPT plan through Codex), so there are no extra AI costs. Everything stays on your machine in one folder.": "Sellbird funciona con tu suscripción Claude Max (o, si lo eliges, con tu plan de ChatGPT a través de Codex), así que no hay costos adicionales de IA. Todo queda en tu máquina, en una sola carpeta.",
    "Getting started": "Primeros pasos",
    "There are three things to do:": "Hay tres cosas por hacer:",
    "1. Go to the Settings tab and connect an email provider (Gmail recommended) 2. Train Sellbird on your product (through Claude or the command line) 3. Go to the Controls tab and click Start": "1. Ve a la pestaña Configuración y conecta un proveedor de correo (se recomienda Gmail)\n2. Entrena a Sellbird con tu producto (con Claude o por línea de comandos)\n3. Ve a la pestaña Controles y haz clic en Iniciar",
    "Today shows exactly what's done and what still needs to happen.": "Hoy muestra exactamente qué está listo y qué falta por hacer.",
    "Where everything lives": "Dónde está cada cosa",
    "Everything Sellbird needs is inside this one project folder. Nothing is stored elsewhere.": "Todo lo que Sellbird necesita está dentro de esta carpeta del proyecto. No se guarda nada en otro lado.",
    "Your API keys and credentials (never shared or committed)": "Tus llaves de API y credenciales (nunca se comparten ni se suben al repositorio)",
    "Your product info, target customers, and behavior settings": "La información de tu producto, tus clientes objetivo y los ajustes de comportamiento",
    "Sales knowledge files. Edit these to change how Sellbird writes and sells.": "Archivos de conocimiento de ventas. Edítalos para cambiar cómo escribe y vende Sellbird.",
    "Everything Sellbird knows about your product (auto-generated from training)": "Todo lo que Sellbird sabe de tu producto (se genera solo con el entrenamiento)",
    "Prompt templates for each agent. Advanced customization.": "Plantillas de instrucciones para cada agente. Personalización avanzada.",
    "Database with all prospects, campaigns, and conversations": "Base de datos con todos los prospectos, campañas y conversaciones",
    "Log file showing what Sellbird is doing": "Archivo de registro que muestra lo que está haciendo Sellbird",
    "Getting your API keys": "Cómo conseguir tus llaves de API",
    "Instantly API key (legacy)": "Llave de API de Instantly (antiguo)",
    "Instantly is the legacy sending option; Gmail or SMTP is recommended.": "Instantly es la opción de envío antigua; se recomienda Gmail o SMTP.",
    "1. Sign up at": "1. Regístrate en",
    "(you need the Growth plan for API access)": "(necesitas el plan Growth para tener acceso a la API)",
    "2. Go to Settings > Integrations": "2. Ve a Settings > Integrations",
    "3. Copy your API key": "3. Copia tu llave de API",
    "4. Paste it in the Settings tab here": "4. Pégala aquí, en la pestaña Configuración",
    "LinkedIn credentials (optional)": "Credenciales de LinkedIn (opcional)",
    "If you want Sellbird to find prospects on LinkedIn, enter your LinkedIn email and password. Sellbird uses a real browser to search LinkedIn like a human would, with random delays and rate limits to avoid detection.": "Si quieres que Sellbird busque prospectos en LinkedIn, escribe tu correo y tu contraseña de LinkedIn. Sellbird usa un navegador real para buscar en LinkedIn como lo haría una persona, con pausas aleatorias y límites de ritmo para que no lo detecten.",
    "If you skip this, Sellbird will find prospects through Google searches and company website scraping instead.": "Si omites esto, Sellbird buscará prospectos con búsquedas en Google y leyendo los sitios web de las empresas.",
    "Cloudflare Browser Rendering (optional)": "Cloudflare Browser Rendering (opcional)",
    "This is only used during product training (when Sellbird crawls your website to learn about your product). It handles JavaScript-heavy websites that a basic crawler can't read.": "Solo se usa durante el entrenamiento del producto (cuando Sellbird recorre tu sitio web para aprender sobre tu producto). Sirve para sitios con mucho JavaScript que un rastreador básico no puede leer.",
    "(paid Workers plan, ~$5/month)": "(plan Workers de pago, ~$5 USD al mes)",
    "2. Go to Workers & Pages > Browser Rendering": "2. Ve a Workers & Pages > Browser Rendering",
    "3. Create an API token with Browser Rendering Edit permissions": "3. Crea un token de API con permisos Browser Rendering Edit",
    "4. Enter your Account ID and API Token in the Settings tab": "4. Escribe tu Account ID y tu token de API en la pestaña Configuración",
    "Without this, Sellbird uses a built-in crawler that works fine for most websites but can't render JavaScript.": "Sin esto, Sellbird usa un rastreador propio que funciona bien con la mayoría de los sitios, pero no puede renderizar JavaScript.",
    "Common issues": "Problemas comunes",
    "\"command not found: sellbird\"": "\"command not found: sellbird\"",
    "You need to activate the virtual environment first:": "Primero tienes que activar el entorno virtual:",
    "Instantly API returns 401": "La API de Instantly devuelve 401",
    "Your API key is wrong, or you need the Growth plan (the free plan doesn't include API access). Double-check the key in Settings > Integrations in your Instantly dashboard.": "Tu llave de API está mal, o necesitas el plan Growth (el plan gratuito no incluye acceso a la API). Revisa la llave en Settings > Integrations, en tu panel de Instantly.",
    "Claude headless mode fails": "Falla el modo sin interfaz de Claude",
    "Make sure you've run": "Asegúrate de haber ejecutado",
    "in your terminal and have an active Claude Max subscription. Sellbird uses your existing subscription, not a separate API key.": "en tu terminal y de tener una suscripción Claude Max activa. Sellbird usa tu suscripción actual, no una llave de API aparte.",
    "Codex calls fail": "Fallan las llamadas a Codex",
    "With": "Con",
    ", set": ", pon",
    "to an available model ID, including Luna, Sol, or Terra (for example": "en un ID de modelo disponible, incluidos Luna, Sol o Terra (por ejemplo",
    "), or leave it blank to select a listed model. Sellbird runs these models without tools;": "), o déjalo en blanco para que se elija un modelo de la lista. Sellbird ejecuta estos modelos sin herramientas;",
    "also remains supported when present in your account's catalog. Run": "también sigue siendo compatible si aparece en el catálogo de tu cuenta. Ejecuta",
    "and choose \"Sign in with ChatGPT\" (API-key logins are refused). Sellbird never renews your Codex login: if the log says it has expired or is due for renewal, use Codex once or run": "y elige «Sign in with ChatGPT» (los inicios de sesión con llave de API se rechazan). Sellbird nunca renueva tu sesión de Codex: si el registro dice que venció o que hay que renovarla, usa Codex una vez o ejecuta",
    ". Sellbird needs Codex CLI 0.159.3 on macOS or Linux (Codex isn't supported on Windows; use Claude there) and refuses other versions. While Codex can't be used, Sellbird pauses (Today shows \"Codex is paused\" and why), leaves replies and queued emails untouched, and resumes once it's fixed;": ". Sellbird necesita el CLI de Codex 0.159.3 en macOS o Linux (Codex no es compatible con Windows; allí usa Claude) y rechaza otras versiones. Mientras Codex no se pueda usar, Sellbird se pausa (Hoy muestra que Codex está en pausa y por qué), no toca las respuestas ni los correos en cola, y se reanuda cuando se arregle;",
    "checks on demand. If the log says isolation could not be verified, a Codex config layer is forcing a tool, hook, MCP server or custom endpoint back on — Sellbird refuses to send prompts until it is removed. Sellbird never falls back to Claude on its own.": "lo comprueba cuando lo pidas. Si el registro dice que no se pudo verificar el aislamiento, es que una capa de configuración de Codex está forzando una herramienta, un hook, un servidor MCP o un endpoint personalizado — Sellbird se niega a enviar instrucciones hasta que se quite. Sellbird nunca se pasa a Claude por su cuenta.",
    "Sellbird isn't finding prospects": "Sellbird no encuentra prospectos",
    "Check that your ICP (ideal customer profile) in sellbird.yaml has realistic titles, industries, and geography. If LinkedIn is set up, check that the credentials are correct. Check the Activity tab to see what Sellbird has been trying to do.": "Revisa que tu ICP (perfil de cliente ideal) en sellbird.yaml tenga cargos, sectores y zonas realistas. Si LinkedIn está configurado, revisa que las credenciales estén bien. Mira la pestaña Actividad para ver qué ha estado intentando hacer Sellbird.",

    // ── Lista de comprobación (sellbird/dashboard.py, /api/setup-status) ──
    "Python virtual environment": "Entorno virtual de Python",
    "Run: python3 -m venv .venv && source .venv/bin/activate && pip install -e .": "Ejecuta: python3 -m venv .venv && source .venv/bin/activate && pip install -e .",
    "Environment file (.env)": "Archivo de entorno (.env)",
    "Go to the Settings tab to enter your API keys.": "Ve a la pestaña Configuración para escribir tus llaves de API.",
    "Add your Google OAuth client ID and secret in Settings, then sign in on the Inboxes tab (or run 'sellbird gmail auth').": "Agrega el client ID y el secret de OAuth de Google en Configuración y luego inicia sesión en la pestaña Buzones (o ejecuta 'sellbird gmail auth').",
    "Add your Microsoft 365 client and tenant IDs in Settings, then sign in on the Inboxes tab (or run 'sellbird microsoft auth').": "Agrega el client ID y el tenant ID de Microsoft 365 en Configuración y luego inicia sesión en la pestaña Buzones (o ejecuta 'sellbird microsoft auth').",
    "Enter your SMTP host, username, and password in Settings.": "Escribe el servidor, el usuario y la contraseña de SMTP en Configuración.",
    "Enter your Instantly API key in Settings.": "Escribe tu llave de API de Instantly en Configuración.",
    "Email verification key": "Llave de verificación de correos",
    "Add a Reoon (free 600/mo), ZeroBounce, or Hunter key in Settings — without one, found emails stay 'guess' and are never sent.": "Agrega una llave de Reoon (600 gratis al mes), ZeroBounce o Hunter en Configuración — sin una, los correos encontrados quedan como «supuesto» y nunca se les envía.",
    "Train Sellbird on your product. Use the trainer or set up manually through Claude.": "Entrena a Sellbird con tu producto. Usa el entrenador o configúralo a mano con Claude.",
    "Product knowledge trained": "Conocimiento del producto entrenado",
    "Run: sellbird train https://yourwebsite.com (or set up through Claude).": "Ejecuta: sellbird train https://yourwebsite.com (o configúralo con Claude).",
    "LinkedIn credentials": "Credenciales de LinkedIn",
    "Optional. Enter your LinkedIn credentials in Settings to enable LinkedIn prospecting.": "Opcional. Escribe tus credenciales de LinkedIn en Configuración para activar la prospección en LinkedIn.",
    "Cloudflare deep crawling": "Rastreo profundo con Cloudflare",
    "Optional. For JavaScript-rendered website crawling during training.": "Opcional. Para rastrear sitios renderizados con JavaScript durante el entrenamiento.",
    "Warm up your mailbox": "Haz el calentamiento de tu buzón",
    "Warmup: TrulyInbox connected": "Calentamiento: TrulyInbox conectado",
    "Warmup: your own warmup service": "Calentamiento: tu propio servicio de calentamiento",
    "A new mailbox needs 2-4 weeks of warmup before cold email, and warmup keeps it out of spam after that. We recommend TrulyInbox: connect it and Sellbird shows whether your mailbox is warmed.": "Un buzón nuevo necesita de 2 a 4 semanas de calentamiento antes del correo en frío, y después el calentamiento lo mantiene fuera de spam. Recomendamos TrulyInbox: conéctalo y Sellbird te muestra si tu buzón ya está caliente.",

    // ── Hoy: cola y pasos (sellbird/dashboard.py) ──
    "Open the log": "Abrir el registro",
    "Sellbird isn't writing emails: your email rules can't be used": "Sellbird no está escribiendo correos: tus reglas de correo no se pueden usar",
    "Review and resume": "Revisar y reanudar",
    "Finish setting Sellbird up": "Termina de configurar Sellbird",
    "Some required steps are incomplete.": "Faltan algunos pasos obligatorios.",
    "Open setup": "Abrir configuración",
    "Sellbird won't collect anything you haven't approved. Confirm which signals define a good prospect for you.": "Sellbird no recolecta nada que no hayas aprobado. Confirma qué señales definen a un buen prospecto para ti.",
    "Review signals": "Revisar señales",
    "No signals confirmed": "No hay señales confirmadas",
    "Every signal is rejected, so prospecting has nothing to collect.": "Todas las señales están rechazadas, así que la prospección no tiene nada que recolectar.",
    "Signals are confirmed but nothing has been collected. Discovery is free to try — no account needed.": "Las señales están confirmadas pero no se ha recolectado nada. Probar el descubrimiento es gratis — no necesita cuenta.",
    "Find businesses": "Buscar negocios",
    "Reading their websites is free and it is what makes an email specific — who their agency is, what they are missing, whether they are spending on ads.": "Leer sus sitios web es gratis y es lo que hace que un correo sea concreto — quién es su agencia, qué les falta, si están gastando en anuncios.",
    "Sellbird stopped and handed these over: an escalation, or a reply it had no safe answer for. Reply yourself, then close it or hand it back.": "Sellbird se detuvo y te traspasó estas: un escalamiento, o una respuesta para la que no tenía una contestación segura. Responde tú y luego ciérrala o devuélvela.",
    "Read them": "Leerlas",
    "Nothing sends until you approve it. Read them one at a time.": "No se envía nada hasta que lo apruebes. Léelos uno por uno.",
    "Autopilot sends the rest on its own; these wait for you. Read them one at a time.": "El piloto automático envía los demás por su cuenta; estos esperan por ti. Léelos uno por uno.",
    "Open the decisions desk": "Abrir la mesa de decisiones",
    "People replied. Check how Sellbird is handling them.": "Hay personas que respondieron. Mira cómo las está atendiendo Sellbird.",
    "Read conversations": "Leer conversaciones",
    "It can't be used right now.": "No se puede usar en este momento.",
    "Sellbird isn't sending: your email logo can't be used": "Sellbird no está enviando: el logo de tu correo no se puede usar",
    "Sellbird isn't sending: it couldn't handle a reply": "Sellbird no está enviando: no logró atender una respuesta",
    "Sellbird isn't sending: it couldn't read your inbox": "Sellbird no está enviando: no logró leer tu buzón",
    "Sellbird tries again every cycle; if this lasts, check the log.": "Sellbird lo intenta de nuevo en cada ciclo; si esto sigue, revisa el registro.",
    "Run `sellbird gmail auth` to sign in again.": "Ejecuta `sellbird gmail auth` para iniciar sesión de nuevo.",
    "Run `sellbird microsoft auth` to sign in again.": "Ejecuta `sellbird microsoft auth` para iniciar sesión de nuevo.",
    "The mailbox got more mail in the last week than Sellbird reads, so it can't be sure it saw every reply. Send from a dedicated mailbox, or archive old mail.": "El buzón recibió en la última semana más correo del que Sellbird lee, así que no puede estar seguro de haber visto todas las respuestas. Envía desde un buzón dedicado o archiva el correo viejo.",
    "Read their websites": "Leer sus sitios web",
    "Find emails": "Buscar correos",
    "Check emails are real": "Comprobar que los correos existen",
    "Write first emails": "Escribir los primeros correos",
    "Replies": "Respuestas",
    "No replies yet": "Aún no hay respuestas",
    "see Campaigns": "ver Campañas",
    "less than a minute left": "falta menos de un minuto",
    "Wait — Sellbird is working. This page updates by itself.": "Espera — Sellbird está trabajando. Esta página se actualiza sola.",
    "Wait — emails are being found.": "Espera — se están buscando los correos.",
    "A job stopped before finishing. Run it again.": "Una tarea se detuvo antes de terminar. Ejecútala de nuevo.",
    "Search for businesses to get started.": "Busca negocios para empezar.",
    "Search more cities or industries to get more leads.": "Busca en más ciudades o sectores para conseguir más leads.",

    // ── Categorías de señales (sellbird/dashboard.py) ──
    "Discovery — who exists": "Descubrimiento — quién existe",
    "How Sellbird finds businesses at all, and how visible they are. This is the only stage that costs money.": "Cómo encuentra Sellbird los negocios y qué tan visibles son. Es la única etapa que cuesta dinero.",
    "Profile — what they are": "Perfil — qué son",
    "Read from the pages a business already publishes. Free, no AI tokens, three HTTP requests per company. These are the signals that make an email specific.": "Se lee de las páginas que el negocio ya publica. Gratis, sin tokens de IA, tres solicitudes HTTP por empresa. Son las señales que hacen que un correo sea concreto.",
    "People — who decides": "Personas — quién decide",
    "Named humans and whether they're the one who can say yes.": "Personas con nombre y si son quienes pueden decir que sí.",
    "Contactability — can you reach them": "Contacto — si puedes llegarles",
    "Whether the address will actually deliver, and what to do when it won't.": "Si la dirección de verdad recibe el correo, y qué hacer cuando no.",

    // ── Catálogo de señales (sellbird/signals.py) ──
    "Search rank position": "Posición en el buscador",
    "Where the business ranks organically for a '<service> <city>' search (the search phrase is stored with it). The most useful prospecting signal there is: positions 11-30 are the sweet spot — visible enough to be trying, not winning yet. Top 10 are already winning (harder sell); 31+ are cheaper but less motivated. Rank depends on where the searcher stands: this is the view from the city centre.": "En qué posición orgánica aparece el negocio al buscar '<servicio> <ciudad>' (la frase de búsqueda se guarda con el dato). Es la señal de prospección más útil que hay: las posiciones 11 a 30 son el punto ideal — se ve que lo están intentando, pero aún no ganan. Los 10 primeros ya están ganando (venta más difícil); del 31 en adelante sale más barato, pero están menos motivados. La posición depende de dónde esté quien busca: esta es la vista desde el centro de la ciudad.",
    "~$0.006 per search at depth 30 (paid SERP API, Live endpoint)": "~$0.006 USD por búsqueda con profundidad 30 (API de SERP de pago, endpoint Live)",
    "In the Google local 3-pack": "En el paquete local de 3 de Google",
    "Holds one of the three map slots above the organic results for a '<service> <city>' search (value = slot 1-3; ads excluded). These businesses are already winning local search — exclude them to find the ones who aren't, or target them with something else.": "Ocupa uno de los tres puestos del mapa que salen encima de los resultados orgánicos al buscar '<servicio> <ciudad>' (valor = puesto 1 a 3; sin contar anuncios). Estos negocios ya están ganando la búsqueda local — exclúyelos para encontrar a los que no, o búscalos con otra propuesta.",
    "included in the organic rank search above": "incluido en la búsqueda de posición orgánica de arriba",
    "Google Maps rank position": "Posición en Google Maps",
    "Where the business appears in Google Maps for a '<service> <city>' search from the city centre (the search phrase is stored with it). Outside the top 3 on the map means outside the local pack most searchers see. Also finds businesses with no website at all.": "En qué puesto aparece el negocio en Google Maps al buscar '<servicio> <ciudad>' desde el centro de la ciudad (la frase de búsqueda se guarda con el dato). Estar fuera de los 3 primeros del mapa es estar fuera del paquete local que ve la mayoría. También encuentra negocios que no tienen sitio web.",
    "~$0.002 per Maps search of up to 100 results (paid SERP API)": "~$0.002 USD por búsqueda en Maps de hasta 100 resultados (API de SERP de pago)",
    "Discovered via search": "Descubierto por búsqueda",
    "The business appeared in a target-market search — how Sellbird found it at all.": "El negocio apareció en una búsqueda de tu mercado objetivo — así fue como Sellbird lo encontró.",
    "included in the search above": "incluido en la búsqueda de arriba",
    "No website at all": "No tiene sitio web",
    "The business has a listing and a phone number but no site. If you sell websites this is the highest-intent signal that exists — and it is a filter you can query for directly, not something you infer.": "El negocio tiene ficha y teléfono, pero no tiene sitio. Si vendes sitios web, es la señal de mayor intención que existe — y es un filtro que puedes consultar directamente, no algo que se deduce.",
    "included in the business listing lookup": "incluido en la consulta de fichas de negocio",
    "Unclaimed Google listing": "Ficha de Google sin reclamar",
    "Nobody has claimed their Google Business Profile, so they are not managing how they show up locally. Strong signal for anyone selling local marketing.": "Nadie ha reclamado su Perfil de Negocio de Google, así que no están gestionando cómo aparecen localmente. Señal fuerte para quien vende marketing local.",
    "Review rating": "Calificación de reseñas",
    "Their average star rating. Useful in both directions: a low rating is a reputation problem to solve, a high one with few reviews is proof they are good but invisible.": "Su promedio de estrellas. Sirve en ambos sentidos: una calificación baja es un problema de reputación por resolver; una alta con pocas reseñas demuestra que son buenos pero invisibles.",
    "Number of reviews": "Cantidad de reseñas",
    "How many reviews they have. A rough proxy for size and for how much attention they pay to their online presence.": "Cuántas reseñas tienen. Da una idea aproximada del tamaño y de cuánta atención le ponen a su presencia en línea.",
    "Has a marketing/web agency": "Tiene agencia de marketing o web",
    "An agency credited in the site footer ('Website by X'). High-value: it tells you who you're displacing, and every detection builds a roster you can target as a whole book of business. Only recorded when the credit wording is explicit — a wrong incumbent is worse than none.": "Una agencia con crédito en el pie del sitio ('Website by X'). Vale mucho: te dice a quién vas a desplazar, y cada detección arma una lista que puedes trabajar como toda una cartera de clientes. Solo se registra cuando el crédito es explícito — un proveedor actual equivocado es peor que ninguno.",
    "free (homepage HTML)": "gratis (HTML de la página de inicio)",
    "Running Google Ads": "Pauta en Google Ads",
    "Google Ads tag on the site — they are spending on acquisition TODAY. Strong budget signal.": "Etiqueta de Google Ads en el sitio — están gastando HOY en conseguir clientes. Señal fuerte de presupuesto.",
    "Running Meta/Facebook Ads": "Pauta en Meta/Facebook Ads",
    "Meta Pixel on the site — actively spending on paid social.": "Meta Pixel en el sitio — están gastando activamente en pauta en redes sociales.",
    "Website platform / tools": "Plataforma y herramientas del sitio",
    "What the site is built on and which tools it runs (WordPress, Shopify, HubSpot, chat widgets, booking tools).": "Sobre qué está construido el sitio y qué herramientas usa (WordPress, Shopify, HubSpot, widgets de chat, herramientas de reservas).",
    "Missing structured data": "Le faltan datos estructurados",
    "No JSON-LD schema markup — a concrete, checkable SEO gap you can name in an email.": "No tiene marcado de esquema JSON-LD — una falla de SEO concreta y comprobable que puedes mencionar en un correo.",
    "No online booking/scheduling": "Sin reservas ni agendamiento en línea",
    "No booking or scheduling widget detected — leads have to phone in, so after-hours demand is lost.": "No se detectó ningún widget de reservas o agendamiento — los interesados tienen que llamar, así que se pierde la demanda fuera de horario.",
    "Site size": "Tamaño del sitio",
    "Page count from sitemap.xml. A very thin site suggests little investment; a large stale one suggests neglect.": "Número de páginas según sitemap.xml. Un sitio muy pequeño sugiere poca inversión; uno grande y desactualizado sugiere descuido.",
    "free (sitemap.xml)": "gratis (sitemap.xml)",
    "Content gone stale": "Contenido desactualizado",
    "No new content in a long time — content marketing started and abandoned.": "Hace mucho no hay contenido nuevo — empezaron con marketing de contenidos y lo abandonaron.",
    "Blocks AI crawlers": "Bloquea los rastreadores de IA",
    "robots.txt blocks AI crawlers — they'll be invisible in AI search answers.": "robots.txt bloquea los rastreadores de IA — serán invisibles en las respuestas de búsqueda con IA.",
    "free (robots.txt)": "gratis (robots.txt)",
    "Backed by Y Combinator": "Respaldada por Y Combinator",
    "The company says on its own site that it's YC-backed (a batch like W24, a YC badge, or a link to its YC page). Pairs with the YC-startups discovery preset and the startup-founder writing playbook.": "La empresa dice en su propio sitio que la respalda YC (una cohorte como W24, una insignia de YC o un enlace a su página en YC). Va de la mano con la búsqueda predefinida de startups de YC y con la guía de redacción para fundadores de startups.",
    "Went through an accelerator": "Pasó por una aceleradora",
    "The company says on its own site that an accelerator backed it: Techstars, 500 Global, Antler, Entrepreneur First, South Park Commons, Neo, AI Grant, a16z speedrun, Pioneer or Plug and Play, with the cohort when stated. YC is YC_BACKED. Pairs with the accelerator discovery preset and the startup-founder writing playbook.": "La empresa dice en su propio sitio que la respaldó una aceleradora: Techstars, 500 Global, Antler, Entrepreneur First, South Park Commons, Neo, AI Grant, a16z speedrun, Pioneer o Plug and Play, con la cohorte cuando la menciona. YC va en YC_BACKED. Va de la mano con la búsqueda predefinida de aceleradoras y con la guía de redacción para fundadores de startups.",
    "free (homepage and About page)": "gratis (página de inicio y página «Acerca de»)",
    "Announced a funding round": "Anunció una ronda de financiación",
    "The company announces its own raise on its site (\"we raised\", \"Acme raises $12M Series A\"): round, amount and date when stated. Raises over 18 months old aren't written to as news. Pairs with the recently-funded discovery preset.": "La empresa anuncia su propia ronda en su sitio (\"we raised\", \"Acme raises $12M Series A\"): ronda, monto y fecha cuando los menciona. Las rondas de más de 18 meses no se tratan como noticia al escribir. Va de la mano con la búsqueda predefinida de financiación reciente.",
    "free (homepage, About, press page)": "gratis (página de inicio, «Acerca de» y prensa)",
    "Hiring for a relevant role": "Contratando para un cargo pertinente",
    "An open role that implies they're buying in your category right now: one of your hiring_signals roles (or ICP titles) on the Greenhouse, Lever, Ashby or Workable board their site links to, with department, location and posting date, or a role listed on their careers page.": "Una vacante que indica que están comprando en tu categoría en este momento: uno de los cargos de tu hiring_signals (o los cargos del ICP) en la bolsa de Greenhouse, Lever, Ashby o Workable a la que enlaza su sitio, con área, ubicación y fecha de publicación, o un cargo publicado en su página de empleos.",
    "free (careers page or public job-board feed)": "gratis (página de empleos o fuente pública de la bolsa de empleo)",
    "Open roles on their job board": "Vacantes abiertas en su bolsa de empleo",
    "How many roles are open on the Greenhouse, Lever, Ashby or Workable board their site links to. A growing team is a budget signal; zero is a quiet one.": "Cuántas vacantes hay abiertas en la bolsa de Greenhouse, Lever, Ashby o Workable a la que enlaza su sitio. Un equipo que crece es señal de presupuesto; cero es señal de calma.",
    "free (public job-board feed, one request)": "gratis (fuente pública de la bolsa de empleo, una solicitud)",
    "Named contact found": "Se encontró un contacto con nombre",
    "A named person scraped from the team/about page, with their title.": "Una persona con nombre tomada de la página del equipo o de «Acerca de», con su cargo.",
    "free (team page)": "gratis (página del equipo)",
    "Decision-maker title": "Cargo de decisor",
    "Title matches an owner/decision-maker pattern (Owner, President, Practice Manager, Marketing Director).": "El cargo coincide con un patrón de dueño o decisor (Owner, President, Practice Manager, Marketing Director).",
    "Confirmed in a public registry": "Confirmado en un registro público",
    "The person was confirmed in an authoritative public registry (licensing board, professional registry). Also filters out scraping artifacts — a name that matches nothing usually wasn't a person.": "La persona se confirmó en un registro público oficial (junta de licencias, registro profesional). También filtra errores de extracción — un nombre que no coincide con nada normalmente no era una persona.",
    "free (public registry API)": "gratis (API de registro público)",
    "Likely the owner": "Probablemente es el dueño",
    "The company's own website says this person owns or founded it: an Owner/Founder/President title, a sentence like 'owned and operated by' or a schema.org founder. Former, retired and late owners don't count. The evidence is kept with the fact.": "El propio sitio de la empresa dice que esta persona es su dueña o fundadora: un cargo de Owner/Founder/President, una frase como 'owned and operated by' o un fundador en schema.org. No cuentan los dueños anteriores, retirados o fallecidos. La evidencia se guarda con el dato.",
    "free (company website)": "gratis (sitio web de la empresa)",
    "Company email pattern": "Patrón de correo de la empresa",
    "The domain's address format (first.last@, flast@). One real address cracks the whole company.": "El formato de direcciones del dominio (nombre.apellido@, napellido@). Con una dirección real se deduce toda la empresa.",
    "free, or ~1 lookup credit": "gratis, o ~1 crédito de consulta",
    "Email deliverability": "Entregabilidad del correo",
    "Whether the address is verified, catch-all/risky, an unverified guess, or invalid.": "Si la dirección está verificada, es catch-all/riesgosa, es una suposición sin verificar o es inválida.",
    "1 verification credit (free tiers available)": "1 crédito de verificación (hay planes gratuitos)",
    "Contact form available": "Tiene formulario de contacto",
    "A contact form on the site. Worth knowing because it reaches the business without needing an email address at all — and roughly half of domains can't be email-verified.": "Un formulario de contacto en el sitio. Vale la pena saberlo porque permite llegarle al negocio sin necesitar una dirección de correo — y más o menos la mitad de los dominios no permiten verificar correos.",
    "free (site HTML)": "gratis (HTML del sitio)",

    // ── Fuentes de descubrimiento (sellbird/collectors/discover.py) ──
    "Enumerate every business of a type within a radius, with phone, domain, rating and whether the listing is claimed. Best choice for local trades, clinics and contractors.": "Lista todos los negocios de un tipo dentro de un radio, con teléfono, dominio, calificación y si la ficha está reclamada. La mejor opción para oficios locales, clínicas y contratistas.",
    "$0.372 per 1,000 businesses ($0.012/query + $0.00036 each)": "$0.372 USD por cada 1.000 negocios ($0.012 por consulta + $0.00036 por cada uno)",
    "$1 signup credit; $50 minimum deposit to go live": "$1 USD de crédito al registrarte; depósito mínimo de $50 USD para usarlo en real",
    "No email addresses — Sellbird resolves those in a later stage.": "No trae direcciones de correo — Sellbird las resuelve en una etapa posterior.",
    "Search '<service> <city>' from the city centre and record where each business ranks, plus who holds the local 3-pack. Discovers businesses you didn't have AND scores the ones you did.": "Busca '<servicio> <ciudad>' desde el centro de la ciudad y registra en qué posición queda cada negocio, además de quién ocupa el paquete local de 3. Descubre negocios que no tenías Y califica los que ya tenías.",
    "$0.002 per 10 results (Live) — depth 30 costs $0.006 a search": "$0.002 USD por cada 10 resultados (Live) — con profundidad 30 cuesta $0.006 USD por búsqueda",
    "$1 signup credit; free sandbox; $50 minimum deposit to go live": "$1 USD de crédito al registrarte; entorno de pruebas gratis; depósito mínimo de $50 USD para usarlo en real",
    "Google removed 100-results-per-page in September 2025, so depth 100 now costs 10x depth 10. Depth 20-30 is the sweet spot; below rank 30 it is mostly directories anyway. Rank depends on where the searcher stands — this is the view from the city centre.": "Google quitó los 100 resultados por página en septiembre de 2025, así que la profundidad 100 ahora cuesta 10 veces la profundidad 10. Una profundidad de 20 a 30 es el punto ideal; de la posición 30 hacia abajo casi todo son directorios. La posición depende de dónde esté quien busca — esta es la vista desde el centro de la ciudad.",
    "Search Google Maps for '<service> <city>' and record each business's map position, rating, category and claimed status — including businesses with no website at all.": "Busca '<servicio> <ciudad>' en Google Maps y registra la posición en el mapa, la calificación, la categoría y si la ficha está reclamada — incluso de negocios que no tienen sitio web.",
    "$0.002 per search of up to 100 results (Live)": "$0.002 USD por búsqueda de hasta 100 resultados (Live)",
    "Map rank depends heavily on where the searcher stands; Sellbird searches from the city centre at city zoom. Treat it as 'when we searched from downtown', not an absolute position.": "La posición en el mapa depende mucho de dónde esté quien busca; Sellbird busca desde el centro de la ciudad con zoom de ciudad. Tómala como «cuando buscamos desde el centro», no como una posición absoluta.",
    "Fast Google search with rank positions. The easiest one to try: 2,500 free queries, no credit card, one API key.": "Búsqueda rápida en Google con posiciones. La más fácil de probar: 2.500 consultas gratis, sin tarjeta de crédito, una sola llave de API.",
    "~$0.30-$1.00 per 1,000 searches depending on plan": "~$0.30 a $1.00 USD por cada 1.000 búsquedas, según el plan",
    "2,500 queries free, no card required": "2.500 consultas gratis, sin tarjeta",
    "Returns at most 10 results per query, including when a greater depth is requested.": "Devuelve máximo 10 resultados por consulta, incluso si se pide más profundidad.",
    "Free web search with a key. Finds businesses by phrase; it records no search rank, since its ordering isn't Google's.": "Búsqueda web gratis con una llave. Encuentra negocios por frase; no registra posición en el buscador, porque su orden no es el de Google.",
    "free with a key, no card: 30 searches a minute, 500 an hour": "gratis con una llave, sin tarjeta: 30 búsquedas por minuto, 500 por hora",
    "Needs TINYFISH_API_KEY in .env. Sellbird paces itself to 30 searches a minute; a depth-30 phrase is 3 searches, so about 160 phrases an hour fit in the 500. No SERP_RANK: use Serper or DataForSEO SERP for rank signals.": "Necesita TINYFISH_API_KEY en .env. Sellbird se limita a 30 búsquedas por minuto; una frase con profundidad 30 son 3 búsquedas, así que en las 500 caben unas 160 frases por hora. No da SERP_RANK: usa Serper o DataForSEO SERP para las señales de posición.",
    "Free public map data. No signup, no key, no card. Try the whole pipeline for nothing before you pay anyone.": "Datos públicos de mapas, gratis. Sin registro, sin llave, sin tarjeta. Prueba todo el embudo sin costo antes de pagarle a nadie.",
    "unlimited, within community rate etiquette": "ilimitado, respetando el ritmo de uso de la comunidad",
    "Coverage is thin for any trade without a storefront — OSM maps premises, so it holds under 2,000 roofers for the entire US. Great for a free trial run or as a cross-reference; not a complete list.": "La cobertura es escasa para cualquier oficio sin local a la calle — OSM mapea locales, así que tiene menos de 2.000 techadores en todo Estados Unidos. Muy bueno para una prueba gratis o para contrastar; no es una lista completa.",
    "50 credits on signup, no card": "50 créditos al registrarte, sin tarjeta",
    "Google Maps results around each city: phone, website, category, rating and review count for every place. Up to 120 businesses per search.": "Resultados de Google Maps alrededor de cada ciudad: teléfono, sitio web, categoría, calificación y número de reseñas de cada lugar. Hasta 120 negocios por búsqueda.",
    "1 credit per page (up to 20 listings); estimates use $0.01/credit": "1 crédito por página (hasta 20 fichas); las estimaciones usan $0.01 USD por crédito",
    "Google Maps does not say whether a listing is claimed, so the unclaimed-listing signal stays empty. Same key as Scavio Google Search.": "Google Maps no dice si una ficha está reclamada, así que la señal de ficha sin reclamar queda vacía. Usa la misma llave que Scavio Google Search.",
    "Google organic results with rank positions. One Scavio key covers this and Google Maps listings.": "Resultados orgánicos de Google con posiciones. Una sola llave de Scavio sirve para esto y para las fichas de Google Maps.",
    "1 credit per page (up to 10 results); depth 30 estimated at $0.03": "1 crédito por página (hasta 10 resultados); la profundidad 30 se estima en $0.03 USD",
    "Results come from google.com in English (US) unless the search names another place. Depth 20-30 is the sweet spot.": "Los resultados vienen de google.com en inglés (EE. UU.), salvo que la búsqueda nombre otro lugar. Una profundidad de 20 a 30 es el punto ideal.",

    // ══════════ Versión 0.5.0 ══════════

    // ── 0.5 · Menú, encabezados y textos fijos (index.html) ──
    "Sellbird, Today": "Sellbird, Hoy",
    "Open the engine controls": "Abrir los controles del motor",
    "Your agent. Open its settings": "Tu agente. Abrir su configuración",
    "Your agent": "Tu agente",
    "What is waiting on you, and how the pipeline is moving.": "Lo que espera por ti y cómo va avanzando el embudo.",
    "What your agent did": "Lo que hizo tu agente",
    "Show all": "Ver todo",
    "People found": "Personas encontradas",
    "Every line comes from a record: what your agent did through Sellbird, and what you decided.": "Cada línea sale de un registro: lo que hizo tu agente a través de Sellbird y lo que decidiste tú.",
    "Calendar": "Calendario",
    "What goes out and when, and who agreed to meet.": "Qué sale y cuándo, y quién aceptó reunirse.",
    "Numbers": "Cifras",
    "People found, emails sent and replies, week by week and by campaign.": "Personas encontradas, correos enviados y respuestas, semana a semana y por campaña.",
    "Texts": "Mensajes de texto",
    "Texts wait here for your approval, then go out through your own Twilio number. Only to people who said yes, never in quiet hours.": "Los mensajes de texto esperan aquí tu aprobación y luego salen por tu propio número de Twilio. Solo a quienes dijeron que sí, nunca en horas de silencio.",
    "Everything Sellbird does": "Todo lo que hace Sellbird",
    "Every part of the suite, what it does and whether it is set up. Set any of it up here, or ask your agent.": "Cada función de la suite, qué hace y si ya está configurada. Configura cualquiera aquí, o pídeselo a tu agente.",
    "Leads": "Leads",
    "People who came to you: a form they filled in, or a lead you or your agent added. Each gets a first answer that waits for your approval.": "Personas que llegaron a ti: por un formulario que llenaron, o un lead que agregaste tú o tu agente. Cada una recibe una primera respuesta que espera tu aprobación.",
    "Mentions": "Menciones",
    "Where people wrote about you, a competitor, or the thing you sell. Make one a lead, copy a reply to post yourself, or skip it. Sellbird never posts.": "Dónde escribieron sobre ti, sobre un competidor o sobre lo que vendes. Convierte una mención en lead, copia una respuesta para publicarla tú mismo, u omítela. Sellbird nunca publica.",
    "What is watched": "Qué se vigila",
    "Brand mentions": "Menciones de marca",
    "The names and questions Sellbird searches for, and where it looks. It checks in a few times a day. It never posts and signs in to no social account.": "Los nombres y las preguntas que busca Sellbird, y dónde los busca. Revisa unas cuantas veces al día. Nunca publica ni inicia sesión en ninguna cuenta de redes sociales.",
    "Check now": "Revisar ahora",
    "Social": "Redes sociales",
    "Playbooks your agent follows, and the posts it drafts. Every post waits for you. Sellbird posts nothing itself and stores no social logins.": "Las guías que sigue tu agente y las publicaciones que redacta. Cada publicación espera por ti. Sellbird no publica nada por su cuenta ni guarda accesos a redes sociales.",
    "Texting and consent": "Mensajes de texto y consentimiento",
    "Who said yes to texts and calls, who must never be contacted, and your own Twilio account. Sellbird checks all of it in code before anything goes out.": "Quién dijo que sí a mensajes de texto y llamadas, a quién no se debe contactar nunca, y tu propia cuenta de Twilio. Sellbird lo comprueba todo en el código antes de que salga algo.",
    "Email records": "Registros de correo",
    "Four DNS records decide whether mail from your domain is trusted. Sellbird reads them and says what to change. It never changes them.": "Cuatro registros DNS deciden si el correo de tu dominio es confiable. Sellbird los lee y te dice qué cambiar. Nunca los cambia.",
    "Check again": "Revisar de nuevo",
    "Opt-outs and bounces": "Bajas y rebotes",
    "Everyone Sellbird will never email again, and why. This is the record to show if anyone asks.": "Todas las personas a las que Sellbird no les volverá a escribir, y por qué. Este es el registro para mostrar si alguien pregunta.",
    "Limits and rules": "Límites y reglas",
    "The stop button, every limit on what goes out, and every rule that lets something send without you.": "El botón de parada, todos los límites de lo que sale y todas las reglas que permiten que algo se envíe sin ti.",
    "Your coding agent works Sellbird for you through its own key. Here is what it may do, everything it did, and the switch that cuts it off.": "Tu agente de programación maneja Sellbird por ti con su propia llave. Aquí está lo que puede hacer, todo lo que hizo y el interruptor que le corta el acceso.",
    "Events and webhooks": "Eventos y webhooks",
    "Every reply, new lead, booking and stage change can be sent, signed, to a tool you choose: Zapier, n8n, your CRM, your own code.": "Cada respuesta, lead nuevo, reunión agendada y cambio de etapa se puede enviar, firmado, a la herramienta que elijas: Zapier, n8n, tu CRM o tu propio código.",
    "Send a test event": "Enviar un evento de prueba",
    "Set up": "Configuración",
    "Everything Sellbird works from and sends through. Change it here, or ask your coding agent.": "Todo aquello en lo que Sellbird se basa y por donde envía. Cámbialo aquí, o pídeselo a tu agente de programación.",
    "Your agent suggests signals from what you sell. You confirm which ones count. Nothing is collected until you do.": "Tu agente sugiere señales a partir de lo que vendes. Tú confirmas cuáles cuentan. No se recolecta nada hasta que lo hagas.",
    "Ask your agent to suggest signals": "Pedirle a tu agente que sugiera señales",
    "A prospect list is a query, not a file. Pick the signals a good prospect must have, and any that disqualify them, and see how many companies match right now.": "Una lista de prospectos es una consulta, no un archivo. Elige las señales que debe tener un buen prospecto, y las que lo descartan, y mira cuántas empresas coinciden en este momento.",
    "Find businesses matching your ICP. Pick a source, see what it will cost, then run it. Nothing is called until you press the button.": "Encuentra negocios que encajen con tu ICP. Elige una fuente, mira cuánto va a costar y luego ejecútala. No se consulta nada hasta que oprimas el botón.",
    "Start free.": "Empieza gratis.",
    "OpenStreetMap needs no account. When it runs thin, these are the ones we recommend:": "OpenStreetMap no necesita cuenta. Cuando se quede corto, estos son los que recomendamos:",
    "Organizations Sellbird has researched, best fit first. Open one to see its people.": "Organizaciones que Sellbird ha investigado, primero las de mayor afinidad. Abre una para ver sus personas.",
    "People": "Personas",
    "Everyone Sellbird has found, how sure it is of their address, and where each one stands.": "Todas las personas que Sellbird ha encontrado, qué tan seguro está de su dirección y en qué va cada una.",
    "Looking for": "Qué se busca",
    "Outbound": "Prospección",
    "Inbound": "Entrantes",
    "Drafts": "Borradores",
    "Every reply to your outreach, and how Sellbird handled it. Drafted answers wait for you in the Outbox.": "Cada respuesta a tu prospección y cómo la manejó Sellbird. Las respuestas redactadas esperan por ti en la Bandeja de salida.",
    "Sending and keys": "Envío y llaves",
    ". Set": ". Define",
    "Use a mailbox on a dedicated secondary domain. Create an OAuth client (type \"Desktop app\") in Google Cloud Console → Gmail API, paste the id and secret, save, then sign in under Set up, Inboxes (or run": "Usa un buzón en un dominio secundario dedicado. Crea un cliente OAuth (tipo «Desktop app») en Google Cloud Console → Gmail API, pega el id y el secret, guarda y luego inicia sesión en Configuración, Buzones (o ejecuta",
    "as \"Public client/native\". Paste both IDs here, save, then sign in under Set up, Inboxes (or run": "como «Public client/native». Pega aquí los dos ID, guarda y luego inicia sesión en Configuración, Buzones (o ejecuta",
    "600 free/mo, reoon.com/email-verifier": "600 gratis al mes, reoon.com/email-verifier",
    "100 free/mo, best for M365/Workspace catch-alls": "100 gratis al mes, el mejor para catch-all de M365/Workspace",
    "Engine": "Motor",
    "Start and stop Sellbird's heartbeat loop, and watch what it is doing.": "Inicia y detén el ciclo automático de Sellbird y mira lo que está haciendo.",
    "News and updates": "Noticias y novedades",
    "New releases, features and the roadmap are posted first on X:": "Las versiones nuevas, las funciones y la hoja de ruta se publican primero en X:",
    "follow @sellbirdagent": "sigue a @sellbirdagent",
    ". Questions and bugs go to": ". Las preguntas y los errores van a",
    "GitHub issues": "GitHub issues",
    "4. Paste it under Set up, Sending and keys": "4. Pégala en Configuración, Envío y llaves",
    "4. Enter your Account ID and API Token under Set up, Sending and keys": "4. Escribe tu Account ID y tu token de API en Configuración, Envío y llaves",
    "checks on demand. If the log says isolation could not be verified, a Codex config layer is forcing a tool, hook, MCP server or custom endpoint back on. Sellbird refuses to send prompts until it is removed. Sellbird never falls back to Claude on its own.": "lo comprueba cuando lo pidas. Si el registro dice que no se pudo verificar el aislamiento, es que una capa de configuración de Codex está forzando una herramienta, un hook, un servidor MCP o un endpoint propio. Sellbird se niega a enviar instrucciones hasta que se quite. Sellbird nunca pasa a Claude por su cuenta.",
    "Check that your ICP (ideal customer profile) in sellbird.yaml has realistic titles, industries, and geography. If LinkedIn is set up, check that the credentials are correct. Check Set up, Activity to see what Sellbird has been trying to do.": "Revisa que tu ICP (perfil de cliente ideal) en sellbird.yaml tenga cargos, sectores y zonas realistas. Si LinkedIn está configurado, revisa que las credenciales estén correctas. Mira Configuración, Actividad para ver qué ha estado intentando hacer Sellbird.",
    "Finish setting up": "Termina de configurar",
    "Export": "Exportar",
    "Emails waiting for you. Read one, decide, move on.": "Correos que esperan por ti. Lee uno, decide y sigue.",
    "Model usage": "Uso del modelo",

    // ── 0.5 · Agente: nombre, estado y registro ──
    "Your agent can't do this; only you can": "Tu agente no puede hacer esto; solo tú",
    "Only you": "Solo tú",
    "You": "Tú",
    "is working": "está trabajando",
    "connected": "conectado",
    "Agent not connected": "Agente sin conectar",
    "Agent cut off": "Agente sin acceso",
    "a change": "un cambio",
    "Through Sellbird": "A través de Sellbird",
    "Your agent added a lead": "Tu agente agregó un lead",
    "A form email became a lead": "Un correo de formulario se convirtió en lead",
    "You added a lead": "Agregaste un lead",
    "on your never-email list, no answer drafted": "está en tu lista de nunca escribir, no se redactó respuesta",
    "a new person": "una persona nueva",
    "A first answer to a lead was drafted": "Se redactó una primera respuesta para un lead",
    "it waits in the Outbox": "espera en la Bandeja de salida",
    "You set a lead aside": "Dejaste un lead a un lado",
    "Checked for mentions": "Buscó menciones",
    "Your agent proposed a term to watch": "Tu agente propuso un término para vigilar",
    "off until you turn it on": "desactivado hasta que lo actives",
    "You started watching a term": "Empezaste a vigilar un término",
    "A mention became a lead": "Una mención se convirtió en lead",
    "it waits for you": "espera por ti",
    "You approved a social post": "Aprobaste una publicación para redes",
    "A social post you approved was marked as posted": "Una publicación que aprobaste se marcó como publicada",
    "Sent a text": "Envió un mensaje de texto",
    "You approved a text": "Aprobaste un mensaje de texto",
    "Held a text: the consent check said no": "Retuvo un mensaje de texto: la comprobación de consentimiento dijo que no",
    "A number replied STOP": "Un número respondió STOP",
    "You recorded consent": "Registraste un consentimiento",
    "texts": "mensajes de texto",
    "yes": "sí",
    "taken back": "retirado",
    "Claude Code": "Claude Code",
    "Claude desktop": "Claude desktop",
    "an agent": "un agente",
    "Opened the dashboard in its browser pane": "Abrió el panel en su ventana de navegador",
    "You cut your agent off": "Le cortaste el acceso a tu agente",
    "You let your agent back in": "Le devolviste el acceso a tu agente",
    "You signed your agent's browser panes out": "Cerraste la sesión de las ventanas de navegador de tu agente",
    "This sign-in link was used already or has expired. Ask your agent to open the dashboard again.": "Este enlace de inicio de sesión ya se usó o venció. Pídele a tu agente que abra el panel de nuevo.",
    "The saved token was not accepted (the dashboard may have signed this tab out).": "El token guardado no fue aceptado (puede que el panel haya cerrado la sesión de esta pestaña).",
    "Export failed. Is the dashboard still running?": "La exportación falló. ¿El panel sigue en marcha?",

    // ── 0.5 · Navegación ──
    "Waiting for you": "Esperan por ti",
    "Overview": "Resumen",
    "Back": "Volver",
    "Views": "Vistas",

    // ── 0.5 · Hoy ──
    "Sellbird has everything it needs. Anything that takes a decision, like an email to approve or a signal to confirm, shows up here.": "Sellbird tiene todo lo que necesita. Todo lo que requiera una decisión, como un correo por aprobar o una señal por confirmar, aparece aquí.",
    "Nothing sends until you approve it, unless you turned on autopilot.": "Nada se envía hasta que lo apruebes, a menos que hayas activado el piloto automático.",
    "Can't reach Sellbird right now. The numbers below may be old.": "No hay conexión con Sellbird en este momento. Las cifras de abajo pueden estar desactualizadas.",
    "is working; nothing new since yesterday.": "está trabajando; no hay nada nuevo desde ayer.",
    "Nothing new since yesterday.": "No hay nada nuevo desde ayer.",
    "Nothing needs you.": "Nada requiere tu atención.",
    "All clear": "Todo al día",
    "Use the free ones": "Usar las gratuitas",
    "Using the free sources. You can add a paid one any time.": "Se usan las fuentes gratuitas. Puedes agregar una de pago cuando quieras.",
    "Sellbird is working through the queries. Results land under People, Companies, and the run log is on Today.": "Sellbird está procesando las consultas. Los resultados llegan a Personas, Empresas, y el registro de la ejecución está en Hoy.",
    "for example organic rank 11 to 30; leave a side blank for no limit": "por ejemplo, posición orgánica 11 a 30; deja un lado vacío para no poner límite",
    "Export failed. Retry": "La exportación falló. Reintentar",
    "Saved. Enter a new value to change it.": "Guardado. Escribe un valor nuevo para cambiarlo.",
    "sign in under Inboxes": "inicia sesión en Buzones",
    "Saved. Now sign in under Set up, Inboxes.": "Guardado. Ahora inicia sesión en Configuración, Buzones.",
    "Save failed. Is the dashboard still running?": "No se pudo guardar. ¿El panel sigue en marcha?",
    "Sellbird is running. Open the engine controls.": "Sellbird está en marcha. Abrir los controles del motor.",
    "Sellbird is stopped. Open the engine controls.": "Sellbird está detenido. Abrir los controles del motor.",

    // ── 0.5 · Bandeja de salida ──
    "a postal address": "una dirección postal",
    "a way to opt out": "una forma de darse de baja",
    "Add your address": "Agrega tu dirección",
    "Approved and scheduled": "Aprobados y programados",
    "See the calendar": "Ver el calendario",
    "Open the numbers": "Abrir las cifras",
    "Check your inboxes": "Revisa tus buzones",
    "ask your agent": "pídeselo a tu agente",
    "no reason was recorded for this one, so check their site before you approve.": "no quedó registrado el motivo de este, así que revisa su sitio antes de aprobarlo.",
    "Keys": "Teclas",
    "move,": "moverse,",
    "Approved. It sends on schedule.": "Aprobado. Se envía según lo programado.",
    "Skipped. This email won't go out.": "Omitido. Este correo no saldrá.",
    "All approved": "Todo aprobado",
    ", then": "y luego",
    ", both under Set up. OpenStreetMap is free and needs no account.": ", ambos en Configuración. OpenStreetMap es gratis y no necesita cuenta.",
    "Unnamed": "Sin nombre",

    // ── 0.5 · Personas ──
    "Talking": "En conversación",
    "Proposal": "Propuesta",
    "Cold email": "Correo en frío",
    "Import": "Importación",
    "Nobody is talking to you yet.": "Todavía nadie está conversando contigo.",
    "No one here yet": "Todavía no hay nadie aquí",
    "Filter by stage": "Filtrar por etapa",
    "Search people": "Buscar personas",
    "Filter by source": "Filtrar por origen",
    "Choose who to look for": "Elige a quién buscar",
    "Could not move them.": "No se pudo mover a esa persona.",
    "That time was not understood. Try 2026-03-10 15:00.": "No se entendió esa hora. Prueba con 2026-03-10 15:00.",
    "Follow-ups stop.": "Los seguimientos se detienen.",
    "Could not record the meeting.": "No se pudo registrar la reunión.",
    "Stage": "Etapa",
    "Where they came from": "De dónde llegó",
    "Move to": "Mover a",
    "Tell Sellbird something before it writes to this person": "Dile algo a Sellbird antes de que le escriba a esta persona",
    "Everyone": "Todos",
    "All sources": "Todos los orígenes",

    // ── 0.5 · Campañas, conversaciones y buzones ──
    "New sequences are": "Las secuencias nuevas tienen",
    "long. There is no fixed limit: set": ". No hay un límite fijo: define",
    "in sellbird.yaml, or ask your coding agent. Follow-ups to a person stop on a reply, a booked meeting or an opt-out.": "en sellbird.yaml, o pídeselo a tu agente de programación. Los seguimientos a una persona se detienen con una respuesta, una reunión agendada o una baja.",
    "No prospects have replied so far. When they do, the Handler agent classifies each reply and responds. Every thread shows up here.": "Hasta ahora ningún prospecto ha respondido. Cuando lo hagan, el agente Handler clasifica cada respuesta y contesta. Todos los hilos aparecen aquí.",
    "Your main mailbox comes from sellbird.yaml: its address is persona.email, its daily cap is channels.email.per_inbox_daily_cap, and pausing it pauses all sending, in the Outbox.": "Tu buzón principal viene de sellbird.yaml: su dirección es persona.email, su tope diario es channels.email.per_inbox_daily_cap, y pausarlo pausa todos los envíos, en la Bandeja de salida.",
    "Paste its Client ID and Client secret in Sending and keys, under Gmail, and save.": "Pega su Client ID y su Client secret en Envío y llaves, en la parte de Gmail, y guarda.",
    "Paste the Application (client) ID and tenant ID in Sending and keys, under Microsoft 365, and save.": "Pega el Application (client) ID y el tenant ID en Envío y llaves, en la parte de Microsoft 365, y guarda.",
    "Open Sending and keys": "Abrir Envío y llaves",

    // ── 0.5 · Calendario ──
    "Couldn't read the calendar": "No se pudo leer el calendario",
    "this month": "este mes",
    "Someone": "Alguien",
    "Meeting": "Reunión",
    "New conversations": "Conversaciones nuevas",
    "Previous (left arrow)": "Anterior (flecha izquierda)",
    "Today (T)": "Hoy (T)",
    "Next (right arrow)": "Siguiente (flecha derecha)",
    "View": "Vista",
    "Week": "Semana",
    "Month": "Mes",
    "Open the Outbox": "Abrir la Bandeja de salida",
    "All day": "Todo el día",
    "Pick a day to see what is on it.": "Elige un día para ver qué tiene.",
    "Nothing went out this day.": "Ese día no salió nada.",
    "Nothing is scheduled this day.": "No hay nada programado para ese día.",
    "Nothing this week.": "Nada esta semana.",
    "Nothing this month.": "Nada este mes.",
    "No time given": "Sin hora definida",
    "Nothing today.": "Nada para hoy.",
    "No meetings booked yet": "Todavía no hay reuniones agendadas",
    "When someone books, mark it on their page in People, or let your agent record it. Their follow-ups stop.": "Cuando alguien agende, márcalo en su página en Personas, o deja que tu agente lo registre. Sus seguimientos se detienen.",
    "Your booking link": "Tu enlace de agendamiento",
    ". Replies to interested people offer it.": ". Las respuestas a los interesados lo ofrecen.",
    "None yet. With one, replies to interested people offer it.": "Todavía no hay. Cuando lo tengas, las respuestas a los interesados lo ofrecen.",
    "Change": "Cambiar",
    "Add a booking link": "Agregar un enlace de agendamiento",
    "Meetings booked": "Reuniones agendadas",
    "A booking stops that person's follow-ups. The meeting itself lives on your own calendar.": "Una reunión agendada detiene los seguimientos de esa persona. La reunión como tal queda en tu propio calendario.",
    "Booking": "Agendamiento",
    "Meetings": "Reuniones",

    // ── 0.5 · Cifras ──
    "Couldn't read the numbers": "No se pudieron leer las cifras",
    "Nothing sent yet": "Todavía no se ha enviado nada",
    "Over time": "A lo largo del tiempo",
    "All campaigns": "Todas las campañas",
    "everyone found": "todos los encontrados",
    "Series": "Series",
    "From found to meeting": "De encontrados a reunión",
    "Breakdown": "Desglose",
    "Break down by": "Desglosar por",
    "By campaign": "Por campaña",
    "By inbox": "Por buzón",
    "Ask your coding agent:": "Pregúntale a tu agente de programación:",
    "\"Which Sellbird campaign has the best reply rate, and why?\"": "«¿Qué campaña de Sellbird tiene la mejor tasa de respuesta y por qué?»",
    "No inboxes yet": "Todavía no hay buzones",
    "A campaign shows here once Sellbird writes one.": "Una campaña aparece aquí cuando Sellbird escriba una.",
    "Add an inbox and what it sends shows here.": "Agrega un buzón y aquí aparece lo que envía.",
    "Open Inboxes": "Abrir Buzones",
    "Inbox": "Buzón",
    "Reply rate": "Tasa de respuesta",
    "none sent": "sin envíos",
    "all time": "todo el historial",
    "Since the first record": "Desde el primer registro",
    "Show the numbers": "Mostrar las cifras",
    "Day": "Día",
    "Chart": "Gráfica",
    "Pick a series to show.": "Elige una serie para mostrar.",
    "Range": "Rango",
    "Who was found": "A quién se encontró",
    "Nobody was found in this range. Sellbird adds people as it reads company sites.": "No se encontró a nadie en este rango. Sellbird agrega personas a medida que lee los sitios de las empresas.",
    "What went out": "Qué salió",
    "Nothing went out in this range. An email sends once you approve it.": "No salió nada en este rango. Un correo se envía cuando lo apruebas.",
    "Who replied": "Quién respondió",
    "Nobody replied in this range.": "Nadie respondió en este rango.",
    "Who booked": "Quién agendó",
    "No meetings were booked in this range.": "No se agendaron reuniones en este rango.",
    "The newest 200": "Los 200 más recientes",
    "The newest 100. Set up, Activity has every action Sellbird took.": "Los 100 más recientes. En Configuración, Actividad están todas las acciones de Sellbird.",

    // ── 0.5 · Todo lo que hace Sellbird (suite) ──
    "Couldn't read the suite": "No se pudo leer la suite",
    "or ask your agent": "o pídeselo a tu agente",
    "Phone line and hosted forms need an address the internet can reach, so they are coming with hosted Sellbird, not this app. Ask your agent:": "La línea telefónica y los formularios alojados necesitan una dirección accesible desde internet, así que llegarán con Sellbird alojado, no con esta aplicación. Pregúntale a tu agente:",
    "\"What is left to switch on in Sellbird?\"": "«¿Qué falta por activar en Sellbird?»",
    "Everything you can run here is set up": "Todo lo que puedes usar aquí ya está configurado",
    "See everything Sellbird does": "Ver todo lo que hace Sellbird",

    // ── 0.5 · Configuración ──
    "Sellbird thinks with": "Sellbird piensa con",
    ". Everything below is what it can do for you, and what is on.": ". Todo lo de abajo es lo que puede hacer por ti y lo que está activo.",
    "Get started": "Para empezar",
    "Finding people": "Búsqueda de personas",
    "Account": "Cuenta",
    "Set up sections": "Secciones de Configuración",
    "Couldn't read the setup steps.": "No se pudieron leer los pasos de configuración.",
    "The addresses Sellbird sends from, and how much each has sent today": "Las direcciones desde las que envía Sellbird y cuánto ha enviado hoy cada una",
    "Domains and email records": "Dominios y registros de correo",
    "SPF, DKIM, DMARC and MX on each domain you send from, and what to fix": "SPF, DKIM, DMARC y MX de cada dominio desde el que envías, y qué corregir",
    "Sending mode and keys": "Modo de envío y llaves",
    "Approval or autopilot, your email provider, and the keys for checking addresses": "Aprobación o piloto automático, tu proveedor de correo y las llaves para verificar direcciones",
    "The stop button, daily limits, quiet hours, and anything that sends without you": "El botón de parada, los límites diarios, las horas de silencio y todo lo que se envía sin ti",
    "Everyone Sellbird will never email again, and why": "Todas las personas a las que Sellbird no les volverá a escribir, y por qué",
    "What you sell, who you sell to, the offer every first email ends with, your address": "Qué vendes, a quién le vendes, la oferta con la que termina cada primer correo y tu dirección",
    "Your agent suggests what marks a good prospect; you confirm which ones count": "Tu agente sugiere qué distingue a un buen prospecto; tú confirmas cuáles cuentan",
    "None yet": "Ninguna todavía",
    "Where Sellbird looks for companies, what each source costs, and a search you run": "Dónde busca empresas Sellbird, cuánto cuesta cada fuente y una búsqueda que ejecutas tú",
    "Leads from your forms": "Leads de tus formularios",
    "Send your form's emails to an inbox Sellbird reads; each one becomes a lead": "Envía los correos de tu formulario a un buzón que Sellbird lea; cada uno se convierte en un lead",
    "What Sellbird watches for, and where it looks": "Qué vigila Sellbird y dónde busca",
    "Your own Twilio number, who said yes to texts and calls, and who must never be contacted": "Tu propio número de Twilio, quién dijo que sí a mensajes de texto y llamadas, y a quién no se debe contactar nunca",
    "Connect and permissions": "Conexión y permisos",
    "Approve or send an email, a reply or a text": "Aprobar o enviar un correo, una respuesta o un mensaje de texto",
    "Buy anything or start a paid search": "Comprar algo o iniciar una búsqueda de pago",
    "Turn sending back on, or turn on autopilot": "Reactivar los envíos o activar el piloto automático",
    "Let itself back in after you cut it off": "Devolverse el acceso después de que se lo cortes",
    "Those stay your clicks, here.": "Eso lo sigues haciendo tú, con tus clics, aquí.",
    "Start and stop the loop that finds, writes and sends, and read its log": "Inicia y detén el ciclo que busca, escribe y envía, y lee su registro",
    "Send every reply, new lead, booking and stage change to the tools you already use": "Envía cada respuesta, lead nuevo, reunión agendada y cambio de etapa a las herramientas que ya usas",
    "Every action Sellbird took, newest first": "Todas las acciones de Sellbird, primero las más recientes",
    "How it works, where files live, and fixes for the usual problems": "Cómo funciona, dónde están los archivos y soluciones a los problemas más comunes",
    "Match your computer, or pick light or dark": "Igual que tu computador, o elige claro u oscuro",
    "News and updates on X": "Noticias y novedades en X",
    "Follow @sellbirdagent for releases and the roadmap": "Sigue a @sellbirdagent para ver las versiones y la hoja de ruta",
    "Every part of the suite": "Todas las funciones de la suite",
    "See every feature, what it does and what is left to switch on": "Mira cada función, qué hace y qué falta por activar",
    "Your coding agent can do most of this for you. Ask it:": "Tu agente de programación puede hacer casi todo esto por ti. Pídele:",
    "\"Check my Sellbird setup and tell me what is left.\"": "«Revisa mi configuración de Sellbird y dime qué falta.»",
    "Ask for more": "Pedir más",
    "Open Signals": "Abrir Señales",
    ", done": ", listo",
    ", next": ", siguiente",
    "Booking and the law": "Agendamiento y ley",
    "Under every cold email, and in replies to interested people": "Debajo de cada correo en frío y en las respuestas a los interesados",
    "Postal address": "Dirección postal",
    "a street address, PO box or virtual mailbox you get mail at": "una dirección física, apartado postal o casillero virtual donde recibas correspondencia",
    "100 Example Street, Springfield": "Calle Ejemplo 100, Ciudad",
    "Opt-out line": "Línea de baja",
    "US law (CAN-SPAM) asks for both in every cold email. Sellbird adds them under each one; never to replies.": "La ley de EE. UU. (CAN-SPAM) exige las dos cosas en cada correo en frío. Sellbird las agrega debajo de cada uno; nunca en las respuestas.",
    "Booking link": "Enlace de agendamiento",
    "offered to people who want to meet": "se les ofrece a quienes quieren reunirse",
    "Save link": "Guardar enlace",
    "A booking link starts with https://": "Un enlace de agendamiento empieza por https://",

    // ── 0.5 · Leads ──
    "From a form email": "De un correo de formulario",
    "Added by your agent": "Agregado por tu agente",
    "Added on the command line": "Agregado por línea de comandos",
    "Added by you": "Agregado por ti",
    "Form": "Formulario",
    "Call": "Llamada",
    "Text": "Mensaje de texto",
    "Mention": "Mención",
    "Referral": "Referido",
    "Other": "Otro",
    "Nobody found": "No se encontró a nadie",
    "Read it yourself": "Léelo tú mismo",
    "Set aside": "Dejar a un lado",
    "Answer where they posted": "Responde donde publicaron",
    "Answer waits for you": "La respuesta espera por ti",
    "Answer approved": "Respuesta aprobada",
    "Answered": "Respondido",
    "Answer rejected": "Respuesta rechazada",
    "Answer cancelled": "Respuesta cancelada",
    "No answer yet": "Todavía sin respuesta",
    "No address": "Sin dirección",
    "Review answer": "Revisar respuesta",
    "Open person": "Abrir persona",
    "Couldn't read your leads": "No se pudieron leer tus leads",
    "All answered": "Todo respondido",
    "Nobody is waiting for an answer. A form fill or a lead your agent adds shows up here.": "Nadie está esperando respuesta. Un formulario diligenciado o un lead que agregue tu agente aparece aquí.",
    "Add a lead by hand": "Agregar un lead a mano",
    "What they said or asked": "Qué dijo o qué preguntó",
    "Add lead": "Agregar lead",
    "An email or a phone is enough. Adding a lead emails nobody: the first answer is drafted and waits in the Outbox.": "Con un correo o un teléfono basta. Agregar un lead no le escribe a nadie: la primera respuesta se redacta y espera en la Bandeja de salida.",
    "No open leads": "No hay leads abiertos",
    "A form fill or a lead your agent adds shows up here, with the answer drafted for it.": "Un formulario diligenciado o un lead que agregue tu agente aparece aquí, con su respuesta ya redactada.",
    "What a lead typed is shown as they typed it. Sellbird never acts on it, and nothing is sent until you approve the answer.": "Lo que escribió un lead se muestra tal como lo escribió. Sellbird nunca actúa con base en eso, y no se envía nada hasta que apruebes la respuesta.",
    "Earlier": "Anteriores",
    "Set up leads from your website": "Configura los leads de tu sitio web",
    "Leads from your website": "Leads de tu sitio web",
    "Connect an inbox Sellbird reads": "Conecta un buzón que Sellbird lea",
    "Connect an inbox": "Conectar un buzón",
    "Sellbird reads": "Sellbird lee",
    "each cycle.": "en cada ciclo.",
    "Connect the mailbox your form's emails will go to.": "Conecta el buzón al que llegarán los correos de tu formulario.",
    "Sellbird reads an inbox only with Gmail, Microsoft 365 or SMTP. On Instantly, add leads by hand or through your agent.": "Sellbird solo lee un buzón con Gmail, Microsoft 365 o SMTP. Con Instantly, agrega los leads a mano o por medio de tu agente.",
    "Send your form's emails there": "Envía allá los correos de tu formulario",
    "Copy the address": "Copiar la dirección",
    "The address your own site's form sends from": "La dirección desde la que envía el formulario de tu sitio",
    "one per line, if it isn't one of those": "una por línea, si no es una de esas",
    "Send a test": "Envía una prueba",
    "Fill in your own form once. The lead shows up here within one cycle, with its first answer drafted.": "Llena tu propio formulario una vez. El lead aparece aquí en un ciclo, con su primera respuesta ya redactada.",
    "Or add a lead by hand": "O agrega un lead a mano",
    "Each line is an email address or a domain.": "Cada línea es una dirección de correo o un dominio.",
    "Copied.": "Copiado.",
    "Added.": "Agregado.",
    "Could not add that lead.": "No se pudo agregar ese lead.",
    "Set aside. No answer will be sent.": "Se dejó a un lado. No se enviará ninguna respuesta.",
    "That did not work.": "Eso no funcionó.",
    "Could not save that.": "No se pudo guardar eso.",

    // ── 0.5 · Menciones ──
    "Hacker News": "Hacker News",
    "News": "Noticias",
    "Reddit": "Reddit",
    "YouTube": "YouTube",
    "Web": "Web",
    "A buyer": "Un comprador",
    "A complaint": "Una queja",
    "Praise": "Elogio",
    "About a competitor": "Sobre un competidor",
    "Looks like a question": "Parece una pregunta",
    "Looks like a complaint": "Parece una queja",
    "You replied": "Respondiste",
    "Now a lead": "Ya es un lead",
    "Noted": "Anotada",
    "Skipped": "Omitida",
    "Draft reply, for you to post from your own account": "Borrador de respuesta, para que la publiques desde tu propia cuenta",
    "written by your agent": "escrita por tu agente",
    "Note": "Nota",
    "Your reply. Sellbird does not post it: copy it and post it yourself.": "Tu respuesta. Sellbird no la publica: cópiala y publícala tú mismo.",
    "A note for yourself": "Una nota para ti",
    "Copy reply": "Copiar respuesta",
    "Open the post": "Abrir la publicación",
    "Edit reply": "Editar respuesta",
    "Write a reply": "Escribir una respuesta",
    "Make a lead": "Convertir en lead",
    "I replied": "Ya respondí",
    "Bring back": "Recuperar",
    "Nothing is being watched yet": "Todavía no se vigila nada",
    "Add your own name first.": "Agrega primero tu propio nombre.",
    "Set up brand mentions": "Configurar menciones de marca",
    "Nothing new": "Nada nuevo",
    "Sellbird has not checked yet. It checks while it runs, or press Check now under What is watched.": "Sellbird todavía no ha revisado. Revisa mientras está en marcha, o usa Revisar ahora en Qué se vigila.",
    "Sellbird never posts for you. A reply is a draft: copy it and post it from your own account. What people wrote is shown as written and never acted on.": "Sellbird nunca publica por ti. Una respuesta es un borrador: cópiala y publícala desde tu propia cuenta. Lo que la gente escribió se muestra tal cual y nunca se actúa con base en eso.",
    "Dealt with": "Atendidas",
    "Your coding agent can sort these and draft the replies. Ask it:": "Tu agente de programación puede clasificarlas y redactar las respuestas. Pídele:",
    "\"Go through my new mentions and draft replies for the buyers.\"": "«Revisa mis menciones nuevas y redacta respuestas para los compradores.»",
    "Couldn't read your mentions": "No se pudieron leer tus menciones",
    "Saved. Copy it and post it yourself.": "Guardado. Cópiala y publícala tú mismo.",
    "Saved.": "Guardado.",
    "Copied. Open the post and paste it in.": "Copiado. Abre la publicación y pégalo.",
    "Could not copy. Select the reply and copy it by hand.": "No se pudo copiar. Selecciona la respuesta y cópiala a mano.",
    "Added to People.": "Se agregó a Personas.",
    "Could not make a lead.": "No se pudo convertir en lead.",
    "Couldn't read brand mentions": "No se pudieron leer las menciones de marca",
    "proposed by your agent": "propuesto por tu agente",
    "On": "Activado",
    "Off": "Desactivado",
    "Needs a key": "Necesita una llave",
    "Add the key": "Agregar la llave",
    "Ask your agent": "Pedirle a tu agente",
    "The last check had a problem": "La última revisión tuvo un problema",
    "Watching": "En vigilancia",
    "Nothing yet": "Todavía nada",
    "Start with your own company name. Nothing is searched until a term is on.": "Empieza con el nombre de tu propia empresa. No se busca nada hasta que haya un término activado.",
    "Watch something": "Vigilar algo",
    "A name or a phrase": "Un nombre o una frase",
    "Example Roofing": "Techos Ejemplo",
    "What it is": "Qué es",
    "Watch": "Vigilar",
    "The whole phrase is searched for, so a short and exact one finds more. For buyers, try the question they ask: \"roofer recommendation Denver\".": "Se busca la frase completa, así que una corta y exacta encuentra más. Para compradores, prueba con la pregunta que hacen: «recomendación de techador en Denver».",
    "Where Sellbird looks": "Dónde busca Sellbird",
    "Sellbird searches and reads. It does not scrape Instagram, TikTok, X, Facebook, LinkedIn or review sites, whose terms forbid it. Web search finds only what a search engine already shows from them.": "Sellbird busca y lee. No extrae datos de Instagram, TikTok, X, Facebook, LinkedIn ni de sitios de reseñas, porque sus condiciones lo prohíben. La búsqueda web solo encuentra lo que un buscador ya muestra de ellos.",
    "and": "y",
    "in .env.": "en .env.",
    "in .env. Add": "en .env. Agrega",
    "Watching.": "En vigilancia.",
    "Could not watch that.": "No se pudo vigilar eso.",
    "Searching. This can take a minute.": "Buscando. Esto puede tardar un minuto.",
    "The check did not run.": "La revisión no se ejecutó.",

    // ── 0.5 · Redes sociales ──
    "Skip this one": "Omitir esta",
    "Copy post": "Copiar publicación",
    "I posted it": "Ya la publiqué",
    "Posted": "Publicada",
    "drafted by your agent": "redactada por tu agente",
    "The post": "La publicación",
    "With it": "La acompaña",
    "Nothing to approve": "Nada por aprobar",
    "A post your agent drafts from a playbook that is on shows up here first.": "Una publicación que tu agente redacte a partir de una guía activada aparece primero aquí.",
    "Your agent can draft a post. Only you can approve one.": "Tu agente puede redactar una publicación. Solo tú puedes aprobarla.",
    "Approved, not posted yet": "Aprobadas, sin publicar todavía",
    "Copy it and post it yourself, or ask your agent to post it from the account you connected to it. Sellbird has no way to post.": "Cópiala y publícala tú mismo, o pídele a tu agente que la publique desde la cuenta que le conectaste. Sellbird no tiene cómo publicar.",
    "Playbooks": "Guías",
    "No playbooks found": "No se encontraron guías",
    "Sellbird ships five in its skills folder. Yours has none it can read.": "Sellbird trae cinco en su carpeta skills. En la tuya no hay ninguna que pueda leer.",
    "A playbook is a file your agent reads:": "Una guía es un archivo que lee tu agente:",
    ". Add your own beside the ones Sellbird ships. Your agent drafts only from the ones that are on.": ". Agrega las tuyas junto a las que trae Sellbird. Tu agente solo redacta a partir de las que están activadas.",
    "Recent": "Recientes",
    "\"Draft a LinkedIn post about the job we finished this week.\"": "«Redacta una publicación de LinkedIn sobre el trabajo que terminamos esta semana.»",
    "Couldn't read your playbooks": "No se pudieron leer tus guías",
    "Approved. Copy it and post it, or ask your agent to.": "Aprobada. Cópiala y publícala, o pídeselo a tu agente.",
    "Marked as posted.": "Se marcó como publicada.",
    "Skipped.": "Omitida.",
    "Saved. It still waits for your approval.": "Guardado. Sigue esperando tu aprobación.",
    "Could not copy. Select the post and copy it by hand.": "No se pudo copiar. Selecciona la publicación y cópiala a mano.",

    // ── 0.5 · Mensajes de texto y consentimiento ──
    "Texting is off": "Los mensajes de texto están desactivados",
    "Turn it on with": "Actívalos con",
    "Set up texting": "Configurar mensajes de texto",
    "Twilio is not connected": "Twilio no está conectado",
    "Couldn't read your texts": "No se pudieron leer tus mensajes de texto",
    "Received": "Recibido",
    "A text you or your agent drafts shows up here first.": "Un mensaje de texto que redactes tú o tu agente aparece primero aquí.",
    "Your agent can draft a text. Only you can approve one.": "Tu agente puede redactar un mensaje de texto. Solo tú puedes aprobarlo.",
    "No texts yet": "Todavía no hay mensajes de texto",
    "Texts in and out are listed here.": "Aquí se listan los mensajes de texto que entran y salen.",
    "Approved and sent.": "Aprobado y enviado.",
    "the consent check said no": "la comprobación de consentimiento dijo que no",
    "It sends on the next cycle.": "Se envía en el próximo ciclo.",
    "Couldn't read texting": "No se pudo leer la configuración de mensajes de texto",
    "Yes": "Sí",
    "Took it back": "Lo retiró",
    "Replied STOP": "Respondió STOP",
    "STOP": "STOP",
    "Your Twilio account": "Tu cuenta de Twilio",
    "Texting": "Mensajes de texto",
    "On. Approved texts go out each cycle.": "Activado. Los mensajes de texto aprobados salen en cada ciclo.",
    "Off. Set": "Desactivado. Define",
    "Twilio": "Twilio",
    "your number": "tu número",
    "not connected": "sin conectar",
    "Sellbird registers no numbers of its own. Inbound texts are read from Twilio each cycle, so nothing has to be reachable from the internet.": "Sellbird no registra números propios. Los mensajes de texto que llegan se leen de Twilio en cada ciclo, así que nada tiene que ser accesible desde internet.",
    "Rules in force": "Reglas vigentes",
    "Only to people who said yes": "Solo a quienes dijeron que sí",
    "No stored yes, no first text. A yes to texts is not a yes to calls.": "Sin un sí guardado, no hay primer mensaje. Un sí a mensajes de texto no es un sí a llamadas.",
    "Always": "Siempre",
    "Quiet hours": "Horas de silencio",
    "STOP means stop": "STOP significa parar",
    "A reply of STOP opts the number out at once and cancels anything queued. Only they can undo it.": "Una respuesta con STOP da de baja el número de inmediato y cancela todo lo que esté en cola. Solo esa persona puede deshacerlo.",
    "Email opt-outs count too": "Las bajas de correo también cuentan",
    "Someone who opted out of email is not texted or called.": "A quien se dio de baja del correo no se le escribe por mensaje de texto ni se le llama.",
    "You approve every text": "Tú apruebas cada mensaje de texto",
    "Your agent can draft. It cannot approve or send.": "Tu agente puede redactar. No puede aprobar ni enviar.",
    "Someone who texts you first may be answered": "A quien te escribe primero se le puede responder",
    "Their message is kept as the record. Turn off with": "Su mensaje queda como el registro. Desactívalo con",
    "These are checked in code at the moment of sending. There is no setting that turns them off.": "Esto se comprueba en el código en el momento de enviar. No hay ningún ajuste que lo desactive.",
    "Record a yes": "Registrar un sí",
    "Phone number": "Número de teléfono",
    "For": "Para",
    "How they agreed": "Cómo dio su consentimiento",
    "Ticked the box on the quote form on March 3": "Marcó la casilla en el formulario de cotización el 3 de marzo",
    "Record their yes": "Registrar su sí",
    "They took it back": "Lo retiró",
    "Never contact this number": "No contactar nunca este número",
    "Write what you would show if anyone asked. A record is never edited: a later no is added after it.": "Escribe lo que mostrarías si alguien preguntara. Un registro nunca se edita: un no posterior se agrega después.",
    "Consent records": "Registros de consentimiento",
    "No one has said yes yet": "Todavía nadie ha dicho que sí",
    "Until someone does, no text can be drafted or sent.": "Mientras nadie lo haga, no se puede redactar ni enviar ningún mensaje de texto.",
    "Never contact": "No contactar nunca",
    "No numbers on the list": "No hay números en la lista",
    "Numbers that reply STOP land here by themselves.": "Los números que responden STOP llegan aquí solos.",
    "Checked before every text, and before every call.": "Se revisa antes de cada mensaje de texto y antes de cada llamada.",
    "Could not record that.": "No se pudo registrar eso.",
    "Could not add that number.": "No se pudo agregar ese número.",
    "Removed from the list.": "Se quitó de la lista.",
    "Could not remove that number.": "No se pudo quitar ese número.",

    // ── 0.5 · Registros de correo ──
    "Where replies and bounces are delivered": "Adónde llegan las respuestas y los rebotes",
    "Which servers may send as your domain": "Qué servidores pueden enviar a nombre de tu dominio",
    "A signature that proves a message is yours": "Una firma que demuestra que un mensaje es tuyo",
    "What receivers do when the other two fail": "Qué hacen los destinatarios cuando fallan los otros dos",
    "Reading your DNS records. This takes a few seconds.": "Leyendo tus registros DNS. Esto tarda unos segundos.",
    "Couldn't check the records": "No se pudieron revisar los registros",
    "No sending address yet": "Todavía no hay dirección de envío",
    "Connect an inbox and Sellbird checks the domain after the @. (Or set": "Conecta un buzón y Sellbird revisa el dominio que va después de la @. (O define",
    "Works, could be better": "Funciona, pero puede mejorar",
    "Needs fixing": "Hay que corregirlo",
    "Could not check": "No se pudo revisar",
    "To fix": "Para corregirlo",
    "Check": "Revisar",
    "Fix": "Corregir",
    "Not checked": "Sin revisar",
    "Records are changed where the domain is registered. A change can take up to a day to show here.": "Los registros se cambian donde está registrado el dominio. Un cambio puede tardar hasta un día en verse aquí.",
    "For blocklists, domain age and warmup, run": "Para listas de bloqueo, antigüedad del dominio y calentamiento, ejecuta",
    ", or ask your agent:": ", o pregúntale a tu agente:",
    "\"Is my sending domain ready?\"": "«¿Mi dominio de envío está listo?»",

    // ── 0.5 · Bajas y rebotes ──
    "Complained": "Se quejó",
    "Imported": "Importado",
    "Couldn't read the list": "No se pudo leer la lista",
    "Search the list": "Buscar en la lista",
    "Search": "Buscar",
    "Add someone": "Agregar a alguien",
    "An address, or a whole domain": "Una dirección, o un dominio completo",
    "pat@example.com or example.com": "pat@example.com o example.com",
    "Never email": "No escribirle nunca",
    "A domain covers everyone at it. Anything queued for them is held back at the moment of sending.": "Un dominio cubre a todas sus personas. Todo lo que esté en cola para ellas se retiene en el momento de enviar.",
    "The list": "La lista",
    "No match": "Sin coincidencias",
    "Nobody yet": "Todavía nadie",
    "Nothing on the list matches that search.": "Nada en la lista coincide con esa búsqueda.",
    "An opt-out or a bounce puts the address here by itself. Nobody has done either yet.": "Una baja o un rebote pone la dirección aquí automáticamente. Todavía no ha pasado ninguna de las dos cosas.",
    "Everyone at this domain": "Todas las personas de este dominio",
    "This address": "Esta dirección",
    "Yes, allow email again": "Sí, permitir correo de nuevo",
    "Keep": "Mantener",
    "Could not add that.": "No se pudo agregar eso.",
    "Removed. Sellbird may email them again.": "Se quitó. Sellbird puede volver a escribirle.",
    "Could not remove that.": "No se pudo quitar eso.",

    // ── 0.5 · Límites y reglas ──
    "Couldn't read the limits": "No se pudieron leer los límites",
    "All sending is paused": "Todos los envíos están en pausa",
    "Sending is on": "Los envíos están activos",
    "One press stops every email and text. Your agent can press it too. Only you can undo it.": "Con un solo clic se detienen todos los correos y mensajes de texto. Tu agente también puede oprimirlo. Solo tú puedes deshacerlo.",
    "Turn sending back on": "Reactivar los envíos",
    "What sends on its own": "Qué se envía solo",
    "Email autopilot": "Piloto automático de correo",
    "On. Emails Sellbird writes go out on schedule, inside the limits here. Ones that link to a site that is not yours still wait for you.": "Activado. Los correos que escribe Sellbird salen según lo programado, dentro de los límites de aquí. Los que enlazan a un sitio que no es tuyo siguen esperando por ti.",
    "Off. Every email, first, follow-up or reply, waits in the Outbox for you.": "Desactivado. Todo correo —primero, seguimiento o respuesta— espera por ti en la Bandeja de salida.",
    "Never. Every text waits for you under Inbound, Texts.": "Nunca. Cada mensaje de texto espera por ti en Entrantes, Mensajes de texto.",
    "Never": "Nunca",
    "Anything your agent writes": "Todo lo que escribe tu agente",
    "Never on its own say-so. It can draft and propose. It cannot approve, send or resume.": "Nunca por decisión propia. Puede redactar y proponer. No puede aprobar, enviar ni reanudar.",
    "Turning autopilot off works at once. There is no other rule that sends without you.": "Desactivar el piloto automático tiene efecto de inmediato. No hay ninguna otra regla que envíe sin ti.",
    "Autopilot is turned on under": "El piloto automático se activa en",
    ", by typing its name. There is no other rule that sends without you.": ", escribiendo su nombre. No hay ninguna otra regla que envíe sin ti.",
    "Email limits": "Límites de correo",
    "Emails a day": "Correos al día",
    "Across every inbox.": "Entre todos los buzones.",
    "Per inbox, a day": "Por buzón, al día",
    "A new inbox ramps up to this.": "Un buzón nuevo sube poco a poco hasta este valor.",
    "Bounce limit": "Límite de rebotes",
    "Past this share of bounces, all sending pauses by itself.": "Si los rebotes pasan de este porcentaje, todos los envíos se pausan solos.",
    "Sending hours": "Horario de envío",
    "No window set.": "No hay horario definido.",
    "Any time": "A cualquier hora",
    "Follow-ups": "Seguimientos",
    "They stop on a reply, a booked meeting or an opt-out.": "Se detienen con una respuesta, una reunión agendada o una baja.",
    "Catch-all addresses": "Direcciones catch-all",
    "Addresses that cannot be confirmed either way.": "Direcciones que no se pueden confirmar ni descartar.",
    "Sent to": "Se les envía",
    "Not sent to": "No se les envía",
    "Change these in": "Cambia esto en",
    ". A running Sellbird picks them up on its next cycle.": ". Si Sellbird está en marcha, toma los cambios en su próximo ciclo.",
    "Text limits": "Límites de mensajes de texto",
    "Approved texts go out each cycle.": "Los mensajes de texto aprobados salen en cada ciclo.",
    "Nothing sends while it is off.": "No se envía nada mientras esté desactivado.",
    "Their local time when Sellbird knows it, else yours.": "La hora local de la persona cuando Sellbird la conoce; si no, la tuya.",
    "Replies to people who text you first": "Respuestas a quienes te escriben primero",
    "Their message counts as the record. A reply still waits for you.": "Su mensaje cuenta como el registro. La respuesta de todos modos espera por ti.",
    "Allowed": "Permitido",
    "Needs a recorded yes": "Necesita un sí registrado",
    "The consent rules themselves are under": "Las reglas de consentimiento como tal están en",
    "and cannot be turned off.": "y no se pueden desactivar.",
    "Sending is back on.": "Los envíos quedaron activos de nuevo.",
    "Could not change the sending mode.": "No se pudo cambiar el modo de envío.",

    // ── 0.5 · Tu agente ──
    "Couldn't read this": "No se pudo leer esto",
    "Tried something that is yours alone": "Intentó algo que solo puedes hacer tú",
    "Done": "Hecho",
    "Refused": "Rechazado",
    "Your agent has access": "Tu agente tiene acceso",
    "Your agent is cut off": "Tu agente no tiene acceso",
    "Every call it makes is refused. Nothing else changes: Sellbird keeps running and your own access is the same.": "Todas sus llamadas se rechazan. Nada más cambia: Sellbird sigue en marcha y tu propio acceso queda igual.",
    "Cut it off": "Cortarle el acceso",
    "Let it back in": "Devolverle el acceso",
    "Its browser pane": "Su ventana de navegador",
    "Signed in in your agent's browser pane": "Sesión iniciada en la ventana de navegador de tu agente",
    "Whoever drives that pane can click most of what you can, Approve included. It can never let your agent back in, resume sending, turn on autopilot, connect an agent or make links for more panes.": "Quien maneje esa ventana puede hacer clic en casi todo lo que puedes tú, incluso en Aprobar. Nunca puede devolverle el acceso a tu agente, reanudar los envíos, activar el piloto automático, conectar un agente ni crear enlaces para más ventanas.",
    "Sign panes out": "Cerrar sesión de las ventanas",
    "No pane is signed in": "No hay ninguna ventana con sesión iniciada",
    "Your agent can open this dashboard in its own browser pane with a link that works once, for two minutes. It never gets your key. Cutting it off signs every pane out.": "Tu agente puede abrir este panel en su propia ventana de navegador con un enlace que sirve una sola vez, durante dos minutos. Nunca recibe tu llave. Cortarle el acceso cierra la sesión de todas las ventanas.",
    "Connect an agent": "Conectar un agente",
    "Looking for agents on this computer...": "Buscando agentes en este computador...",
    "What it may do": "Lo que puede hacer",
    "Today, people, companies, replies, the Outbox, campaigns, numbers, the calendar and the setup checklist.": "Hoy, personas, empresas, respuestas, la Bandeja de salida, campañas, cifras, el calendario y la lista de configuración.",
    "What it can never do": "Lo que nunca puede hacer",
    "Approve or send an email or a text": "Aprobar o enviar un correo o un mensaje de texto",
    "Turn sending back on after a pause": "Reactivar los envíos después de una pausa",
    "Confirm a signal or run a paid search": "Confirmar una señal o ejecutar una búsqueda de pago",
    "Record that someone agreed to texts or calls": "Registrar que alguien aceptó mensajes de texto o llamadas",
    "Take anyone off the never-email or do-not-contact lists": "Sacar a alguien de las listas de nunca escribir o de no contactar",
    "Read or change a key, a password or a setting": "Leer o cambiar una llave, una contraseña o un ajuste",
    "Switch its own access back on": "Reactivar su propio acceso",
    "Yours": "Tuyo",
    "This is a fixed list in the code, not a setting. A new feature is yours alone until it is added to the agent's list.": "Esta es una lista fija en el código, no un ajuste. Una función nueva es solo tuya hasta que se agregue a la lista del agente.",
    "What it did": "Lo que hizo",
    "Every call your agent makes shows up here, including the ones Sellbird refused.": "Cada llamada que hace tu agente aparece aquí, incluso las que Sellbird rechazó.",
    "The newest 100. What it asked for and how it ended; never the contents.": "Las 100 más recientes. Qué pidió y cómo terminó; nunca el contenido.",
    "Connect from a terminal": "Conéctalo desde una terminal",
    "This page can't check your agents.": "Esta página no puede revisar tus agentes.",
    "instead.": "en su lugar.",
    "Reconnect": "Reconectar",
    "Set up from another copy of Sellbird. Reconnect points it at this one.": "Se configuró desde otra copia de Sellbird. Reconectar lo apunta a esta.",
    "Ask it: \"Open Sellbird\" or \"What needs me?\"": "Pídele: «Abre Sellbird» o «¿Qué requiere mi atención?»",
    "Adds Sellbird to its settings. Nothing else in them changes.": "Agrega Sellbird a su configuración. No cambia nada más en ella.",
    "No agent found here": "No se encontró ningún agente aquí",
    "Install Claude Code, Claude desktop or Codex, then come back.": "Instala Claude Code, Claude desktop o Codex y luego vuelve.",
    "Your agent gets its own key, never yours, and no key goes into its settings. A copy of each settings file is kept before it changes. ChatGPT and claude.ai in a browser can't reach Sellbird on this computer: on a ChatGPT plan, use Codex.": "Tu agente recibe su propia llave, nunca la tuya, y ninguna llave queda en su configuración. Se guarda una copia de cada archivo de configuración antes de cambiarlo. ChatGPT y claude.ai en un navegador no pueden llegar a Sellbird en este computador: con un plan de ChatGPT, usa Codex.",
    "This agent uses another Sellbird folder now. Point it at this one instead? The other folder stays as it is.": "Este agente usa ahora otra carpeta de Sellbird. ¿Apuntarlo a esta? La otra carpeta queda como está.",
    "Removed.": "Se quitó.",
    "Connected.": "Conectado.",
    "Could not change that agent.": "No se pudo cambiar ese agente.",
    "Signed out. A pane opened by your agent needs a new link now.": "Sesión cerrada. Una ventana abierta por tu agente ahora necesita un enlace nuevo.",
    "Your agent is cut off.": "Tu agente quedó sin acceso.",
    "Your agent has access again.": "Tu agente tiene acceso de nuevo.",
    "Could not change that.": "No se pudo cambiar eso.",
    "Points at another Sellbird folder": "Apunta a otra carpeta de Sellbird",
    "Points at an older copy": "Apunta a una copia anterior",
    "Can't connect": "No se puede conectar",
    "In Claude Code, start a new session and ask: \"Open Sellbird\".": "En Claude Code, inicia una sesión nueva y pídele: «Abre Sellbird».",
    "In Claude desktop, quit it completely and open it again, then ask: \"Open Sellbird\".": "En Claude desktop, ciérralo por completo y ábrelo de nuevo; luego pídele: «Abre Sellbird».",
    "In Codex, start a new session and ask: \"Open Sellbird\".": "En Codex, inicia una sesión nueva y pídele: «Abre Sellbird».",

    // ── 0.5 · Ficha de la persona ──
    "No such person": "Esa persona no existe",
    "They may have been removed.": "Puede que la hayan quitado.",
    "Back to People": "Volver a Personas",
    "No record. Nothing can go to them on this channel.": "Sin registro. No se le puede enviar nada por este canal.",
    "No yes": "Sin un sí",
    "your agent": "tu agente",
    "Time not given": "Sin hora definida",
    "Never emailed": "No se le escribe nunca",
    "The deal": "El negocio",
    "Worth": "Valor",
    "Send the quote by Friday": "Enviar la cotización antes del viernes",
    "Next step": "Siguiente paso",
    "Notes": "Notas",
    "A meeting is booked": "Hay una reunión agendada",
    "Your agent keeps this up to date too. Moving a stage sends nothing. A booked meeting stops their follow-ups.": "Tu agente también mantiene esto al día. Cambiar de etapa no envía nada. Una reunión agendada detiene sus seguimientos.",
    "Calls and texts": "Llamadas y mensajes de texto",
    "Do not contact": "No contactar",
    "They replied STOP.": "Respondió STOP.",
    "Added by hand.": "Agregado a mano.",
    "Blocked": "Bloqueado",
    "A yes is recorded under Set up, Texting and consent.": "Un sí se registra en Configuración, Mensajes de texto y consentimiento.",
    "Stage history": "Historial de etapas",
    "They were found and have not moved since.": "Se encontró a esta persona y no ha cambiado de etapa desde entonces.",
    "Emails and replies": "Correos y respuestas",
    "Nothing has been written to them yet.": "Todavía no se le ha escrito nada.",
    "What Sellbird found": "Lo que encontró Sellbird",
    "A meeting is booked. Their follow-ups stop. When is it? Optional, for example 2026-03-10 15:00": "Hay una reunión agendada. Sus seguimientos se detienen. ¿Cuándo es? Opcional, por ejemplo 2026-03-10 15:00",
    "Meeting recorded. Follow-ups stop.": "Reunión registrada. Los seguimientos se detienen.",

    // ── 0.5 · Eventos y webhooks ──
    "New lead": "Lead nuevo",
    "Stage change": "Cambio de etapa",
    "Couldn't read the events": "No se pudieron leer los eventos",
    "Not sending": "No está enviando",
    "No endpoint yet": "Todavía no hay un destino",
    "Events are still recorded below. Add an address and Sellbird starts sending to it.": "Los eventos de todos modos quedan registrados abajo. Agrega una dirección y Sellbird empieza a enviarle.",
    "Delivered": "Entregado",
    "Retrying": "Reintentando",
    "Gave up": "Se dejó de intentar",
    "Not wanted": "No solicitado",
    "no time given": "sin hora definida",
    "an endpoint": "un destino",
    "Where events go": "Adónde van los eventos",
    "Add an endpoint": "Agregar un destino",
    "Sellbird-Signature": "Sellbird-Signature",
    "header: an HMAC-SHA256 of the time and the body, made with your secret.": ": un HMAC-SHA256 de la hora y el cuerpo, hecho con tu secreto.",
    "Recent events": "Eventos recientes",
    "Nothing has happened yet": "Todavía no ha pasado nada",
    "A new lead, a reply, a booking or a stage change shows up here the moment it happens.": "Un lead nuevo, una respuesta, una reunión agendada o un cambio de etapa aparece aquí apenas ocurre.",
    "A failed delivery is retried for about two days, then left alone.": "Una entrega fallida se reintenta durante unos dos días y luego se deja así.",
    "Could not send a test event.": "No se pudo enviar un evento de prueba.",
    "A test event from your Sellbird dashboard.": "Un evento de prueba desde tu panel de Sellbird.",

    // ── 0.5 · Textos que llegan del servidor: suite (sellbird/dashboard.py) ──
    "Needs setting up": "Falta configurarlo",
    "Coming with hosted Sellbird": "Llega con Sellbird alojado",
    "Meetings and pipeline": "Reuniones y embudo",
    "Sending from your inboxes": "Envío desde tus buzones",
    "Your own Gmail, Microsoft 365 or SMTP mailbox. Every email waits for your yes.": "Tu propio buzón de Gmail, Microsoft 365 o SMTP. Cada correo espera tu sí.",
    "Finish the steps on Today": "Termina los pasos de Hoy",
    "Warmup": "Calentamiento",
    "Keeps your mailbox out of spam, and tells you when it is ready.": "Mantiene tu buzón fuera del spam y te avisa cuando está listo.",
    "Find customers": "Buscar clientes",
    "Searches for businesses that fit, free from OpenStreetMap or from a paid source.": "Busca negocios que encajen, gratis desde OpenStreetMap o desde una fuente de pago.",
    "What makes a business worth writing to now. Nothing is collected until you confirm it.": "Lo que hace que valga la pena escribirle a un negocio ahora. No se recolecta nada hasta que lo confirmes.",
    "Campaigns and follow-ups": "Campañas y seguimientos",
    "Writes every email and follow-up. Nothing sends without your yes.": "Escribe cada correo y cada seguimiento. Nada se envía sin tu sí.",
    "Social posts": "Publicaciones para redes",
    "Your agent drafts posts from your playbooks, for you to approve and post.": "Tu agente redacta publicaciones a partir de tus guías, para que tú las apruebes y las publiques.",
    "Your form's emails become leads, each with a first answer drafted.": "Los correos de tu formulario se convierten en leads, cada uno con una primera respuesta redactada.",
    "List your form's sender address": "Indica la dirección desde la que envía tu formulario",
    "Texts through your own Twilio number, only to people who said yes.": "Mensajes de texto por tu propio número de Twilio, solo a quienes dijeron que sí.",
    "Finds where people ask about you, a competitor or what you sell.": "Encuentra dónde preguntan por ti, por un competidor o por lo que vendes.",
    "Phone line": "Línea telefónica",
    "Answers calls and books visits. Needs an address the internet can reach.": "Contesta llamadas y agenda visitas. Necesita una dirección accesible desde internet.",
    "Hosted forms": "Formularios alojados",
    "A form Sellbird hosts on your own address.": "Un formulario que Sellbird aloja en tu propia dirección.",
    "Replies offer your own booking link, and a booking stops follow-ups.": "Las respuestas ofrecen tu propio enlace de agendamiento, y una reunión agendada detiene los seguimientos.",
    "Stages and deals": "Etapas y negocios",
    "Everyone by stage, with deal value, next step and history.": "Todas las personas por etapa, con valor del negocio, siguiente paso e historial.",
    "Send every reply, lead, booking and stage change to your other tools.": "Envía cada respuesta, lead, reunión agendada y cambio de etapa a tus otras herramientas.",
    "Your coding agent reads Sellbird and drafts for you. Never sends on its own.": "Tu agente de programación lee Sellbird y redacta por ti. Nunca envía por su cuenta.",

    // ── 0.5 · Del servidor: embudo, menciones y pasos de configuración ──
    "Found": "Encontrados",
    "Your name": "Tu nombre",
    "A competitor": "Un competidor",
    "A question buyers ask": "Una pregunta que hacen los compradores",
    "News articles": "Artículos de noticias",
    "How to install": "Cómo instalarlo",
    "Connect your email": "Conecta tu correo",
    "Add a key": "Agregar una llave",
    "Open Your company": "Abrir Tu empresa",
    "Open Find businesses": "Abrir Buscar negocios",
    "Install Sellbird": "Instala Sellbird",
    "Add your keys": "Agrega tus llaves",
    "Your email and address-checking keys stay on this computer. Add them in Sending and keys.": "Las llaves de tu correo y de verificación de direcciones se quedan en este computador. Agrégalas en Envío y llaves.",
    "Add a key for checking addresses": "Agrega una llave para verificar direcciones",
    "Add a Reoon (free 600/mo), ZeroBounce, or Hunter key in Sending and keys. Without one, found emails stay 'guess' and are never sent.": "Agrega una llave de Reoon (600 gratis al mes), ZeroBounce o Hunter en Envío y llaves. Sin una, los correos encontrados quedan como «supuesto» y nunca se les envía.",
    "Tell Sellbird about your company": "Cuéntale a Sellbird sobre tu empresa",
    "What you sell and who you sell to. Fill in Your company, or ask your agent to train Sellbird on your website.": "Qué vendes y a quién le vendes. Llena Tu empresa, o pídele a tu agente que entrene a Sellbird con tu sitio web.",
    "Teach Sellbird your product": "Enséñale tu producto a Sellbird",
    "Sellbird reads your website to learn what you sell. Ask your agent: \"Train Sellbird on my website.\"": "Sellbird lee tu sitio web para aprender qué vendes. Pídele a tu agente: «Entrena a Sellbird con mi sitio web.»",
    "Connect LinkedIn": "Conecta LinkedIn",
    "Read sites that need JavaScript": "Leer sitios que necesitan JavaScript",
    "Choose how to find businesses and people": "Elige cómo buscar negocios y personas",
    "Sellbird finds both for free: businesses from OpenStreetMap, people from each company's own site. When the free list runs thin, these are the ones we recommend.": "Sellbird encuentra las dos cosas gratis: negocios en OpenStreetMap y personas en el sitio de cada empresa. Cuando la lista gratuita se quede corta, estos son los que recomendamos.",
    "Your agent suggests signals from what you sell. You confirm which ones count.": "Tu agente sugiere señales a partir de lo que vendes. Tú confirmas cuáles cuentan.",
    "That isn't a page.": "Eso no es una página.",
    "Too many clicks. Try again in a moment.": "Demasiados clics. Intenta de nuevo en un momento.",
    "This card has expired. Ask your agent to show it again.": "Esta tarjeta venció. Pídele a tu agente que la muestre de nuevo.",
    "tab id required": "falta el id de la pestaña",
    "unknown stat": "cifra desconocida",
    "start must be a date like 2026-01-31": "start debe ser una fecha como 2026-01-31",
    "1 new lead has no answer yet": "1 lead nuevo todavía no tiene respuesta",
    "Someone reached out. Sellbird drafts a first answer on its next cycle, or your agent can. A drafted answer waits in the Outbox.": "Alguien te escribió. Sellbird redacta una primera respuesta en su próximo ciclo, o puede hacerlo tu agente. La respuesta redactada espera en la Bandeja de salida.",
    "Open leads": "Abrir leads",
    "1 social post drafted": "1 publicación para redes redactada",
    "Each waits for your approval. Nothing is posted until you say so, and Sellbird never posts itself.": "Cada una espera tu aprobación. No se publica nada hasta que lo digas, y Sellbird nunca publica por su cuenta.",
    "1 new mention": "1 mención nueva",
    "Someone wrote about you, a competitor or the thing you sell. Make it a lead, copy a reply to post yourself, or skip it.": "Alguien escribió sobre ti, sobre un competidor o sobre lo que vendes. Conviértela en lead, copia una respuesta para publicarla tú mismo, u omítela.",
    "Wait. Sellbird is working. This page updates by itself.": "Espera. Sellbird está trabajando. Esta página se actualiza sola.",
    "Wait. Emails are being found.": "Espera. Se están buscando los correos.",
    "Discovery: who exists": "Descubrimiento: quién existe",
    "Profile: what they are": "Perfil: qué son",
    "People: who decides": "Personas: quién decide",
    "Contactability: can you reach them": "Contacto: si puedes llegarles",
    "Signals are confirmed but nothing has been collected. Discovery is free to try. No account needed.": "Las señales están confirmadas pero no se ha recolectado nada. Probar el descubrimiento es gratis. No necesita cuenta.",
    "Reading their websites is free and it is what makes an email specific: who their agency is, what they are missing, whether they are spending on ads.": "Leer sus sitios web es gratis y es lo que hace que un correo sea concreto: quién es su agencia, qué les falta, si están gastando en anuncios.",
    "No email addresses. Sellbird resolves those in a later stage.": "No trae direcciones de correo. Sellbird las resuelve en una etapa posterior.",
    "$0.002 per 10 results (Live). Depth 30 costs $0.006 a search": "$0.002 USD por cada 10 resultados (Live). Con profundidad 30 cuesta $0.006 USD por búsqueda",
    "Google removed 100-results-per-page in September 2025, so depth 100 now costs 10x depth 10. Depth 20-30 is the sweet spot; below rank 30 it is mostly directories anyway. Rank depends on where the searcher stands. This is the view from the city centre.": "Google quitó los 100 resultados por página en septiembre de 2025, así que la profundidad 100 ahora cuesta 10 veces la profundidad 10. Una profundidad de 20 a 30 es el punto ideal; de la posición 30 hacia abajo casi todo son directorios. La posición depende de dónde esté quien busca. Esta es la vista desde el centro de la ciudad.",
    "Search Google Maps for '<service> <city>' and record each business's map position, rating, category and claimed status, including businesses with no website at all.": "Busca '<servicio> <ciudad>' en Google Maps y registra la posición en el mapa, la calificación, la categoría y si la ficha está reclamada, incluso de negocios que no tienen sitio web.",
    "Coverage is thin for any trade without a storefront. OSM maps premises, so it holds under 2,000 roofers for the entire US. Great for a free trial run or as a cross-reference; not a complete list.": "La cobertura es escasa para cualquier oficio sin local a la calle. OSM mapea locales, así que tiene menos de 2.000 techadores en todo Estados Unidos. Muy bueno para una prueba gratis o para contrastar; no es una lista completa.",

    // ── 0.5 · Del servidor: catálogo de señales (sellbird/signals.py) ──
    "Where the business ranks organically for a '<service> <city>' search (the search phrase is stored with it). The most useful prospecting signal there is: positions 11-30 are the sweet spot. Visible enough to be trying, not winning yet. Top 10 are already winning (harder sell); 31+ are cheaper but less motivated. Rank depends on where the searcher stands: this is the view from the city centre.": "En qué posición orgánica aparece el negocio al buscar '<servicio> <ciudad>' (la frase de búsqueda se guarda con el dato). Es la señal de prospección más útil que hay: las posiciones 11 a 30 son el punto ideal. Se ve que lo están intentando, pero aún no ganan. Los 10 primeros ya están ganando (venta más difícil); del 31 en adelante sale más barato, pero están menos motivados. La posición depende de dónde esté quien busca: esta es la vista desde el centro de la ciudad.",
    "Holds one of the three map slots above the organic results for a '<service> <city>' search (value = slot 1-3; ads excluded). These businesses are already winning local search. Exclude them to find the ones who aren't, or target them with something else.": "Ocupa uno de los tres puestos del mapa que salen encima de los resultados orgánicos al buscar '<servicio> <ciudad>' (valor = puesto 1 a 3; sin contar anuncios). Estos negocios ya están ganando la búsqueda local. Exclúyelos para encontrar a los que no, o búscalos con otra propuesta.",
    "The business appeared in a target-market search. This is how Sellbird found it at all.": "El negocio apareció en una búsqueda de tu mercado objetivo. Así fue como Sellbird lo encontró.",
    "The business has a listing and a phone number but no site. If you sell websites this is the highest-intent signal that exists. And it is a filter you can query for directly, not something you infer.": "El negocio tiene ficha y teléfono, pero no tiene sitio. Si vendes sitios web, es la señal de mayor intención que existe. Y es un filtro que puedes consultar directamente, no algo que se deduce.",
    "An agency credited in the site footer ('Website by X'). High-value: it tells you who you're displacing, and every detection builds a roster you can target as a whole book of business. Only recorded when the credit wording is explicit. A wrong incumbent is worse than none.": "Una agencia con crédito en el pie del sitio ('Website by X'). Vale mucho: te dice a quién vas a desplazar, y cada detección arma una lista que puedes trabajar como toda una cartera de clientes. Solo se registra cuando el crédito es explícito. Un proveedor actual equivocado es peor que ninguno.",
    "Google Ads tag on the site. They are spending on acquisition TODAY. Strong budget signal.": "Etiqueta de Google Ads en el sitio. Están gastando HOY en conseguir clientes. Señal fuerte de presupuesto.",
    "Meta Pixel on the site. Actively spending on paid social.": "Meta Pixel en el sitio. Están gastando activamente en pauta en redes sociales.",
    "No JSON-LD schema markup. A concrete, checkable SEO gap you can name in an email.": "No tiene marcado de esquema JSON-LD. Una falla de SEO concreta y comprobable que puedes mencionar en un correo.",
    "No booking or scheduling widget detected. Leads have to phone in, so after-hours demand is lost.": "No se detectó ningún widget de reservas o agendamiento. Los interesados tienen que llamar, así que se pierde la demanda fuera de horario.",
    "No new content in a long time. Content marketing started and abandoned.": "Hace mucho no hay contenido nuevo. Empezaron con marketing de contenidos y lo abandonaron.",
    "robots.txt blocks AI crawlers. They'll be invisible in AI search answers.": "robots.txt bloquea los rastreadores de IA. Serán invisibles en las respuestas de búsqueda con IA.",
    "The person was confirmed in an authoritative public registry (licensing board, professional registry). Also filters out scraping artifacts. A name that matches nothing usually wasn't a person.": "La persona se confirmó en un registro público oficial (junta de licencias, registro profesional). También filtra errores de extracción. Un nombre que no coincide con nada normalmente no era una persona.",
    "A contact form on the site. Worth knowing because it reaches the business without needing an email address at all. And roughly half of domains can't be email-verified.": "Un formulario de contacto en el sitio. Vale la pena saberlo porque permite llegarle al negocio sin necesitar una dirección de correo. Y más o menos la mitad de los dominios no permiten verificar correos.",

    // ── 0.5 · Del servidor: lo que puede hacer el agente (sellbird/agent_policy.py) ──
    "Read Today": "Leer Hoy",
    "Read the totals": "Leer los totales",
    "Read the trend": "Leer la tendencia",
    "Read the activity log": "Leer el registro de actividad",
    "Read model usage": "Leer el uso del modelo",
    "Read what is running": "Leer qué está en ejecución",
    "Read the setup checklist": "Leer la lista de configuración",
    "Read the sending mode": "Leer el modo de envío",
    "Read the engine's state": "Leer el estado del motor",
    "Read past runs": "Leer las ejecuciones anteriores",
    "Read campaigns": "Leer las campañas",
    "Read companies": "Leer las empresas",
    "Read a company's people": "Leer las personas de una empresa",
    "Read a company's profile": "Leer el perfil de una empresa",
    "Read people": "Leer las personas",
    "Read one person": "Leer una persona",
    "Read replies": "Leer las respuestas",
    "Read the Outbox": "Leer la Bandeja de salida",
    "Read signals": "Leer las señales",
    "Read the sources for finding businesses": "Leer las fuentes para buscar negocios",
    "Read inboxes": "Leer los buzones",
    "Price a search (runs nothing)": "Cotizar una búsqueda (no ejecuta nada)",
    "Read your company": "Leer Tu empresa",
    "Read who said yes to your offer": "Leer quién aceptó tu oferta",
    "Suggest offers": "Sugerir ofertas",
    "Write a sample email for an offer": "Escribir un correo de muestra para una oferta",
    "Propose an offer for you to confirm": "Proponer una oferta para que la confirmes",
    "Pause one inbox": "Pausar un buzón",
    "Read the calendar": "Leer el calendario",
    "Read the numbers": "Leer las cifras",
    "Read what it did and where things stand": "Leer lo que hizo y cómo van las cosas",
    "Read one number over time": "Leer una cifra a lo largo del tiempo",
    "Read the pipeline": "Leer el embudo",
    "Read events": "Leer los eventos",
    "Read texts and consent": "Leer los mensajes de texto y el consentimiento",
    "Draft a text for you to approve": "Redactar un mensaje de texto para que lo apruebes",
    "Ask whether someone may be called or texted": "Preguntar si a alguien se le puede llamar o escribir por mensaje de texto",
    "Add a number to do-not-contact": "Agregar un número a la lista de no contactar",
    "Move a person's stage": "Cambiar la etapa de una persona",
    "Record a booked meeting": "Registrar una reunión agendada",
    "Change a deal's value, next step or notes": "Cambiar el valor, el siguiente paso o las notas de un negocio",
    "Read the email records check": "Leer la revisión de los registros de correo",
    "Read who is never emailed": "Leer a quién no se le escribe nunca",
    "Read limits and rules": "Leer los límites y las reglas",
    "Read the recommended services": "Leer los servicios recomendados",
    "Read everything Sellbird does, and what is on": "Leer todo lo que hace Sellbird y qué está activo",
    "Read one campaign's numbers": "Leer las cifras de una campaña",
    "Make a one-use link to open the dashboard in its browser pane": "Crear un enlace de un solo uso para abrir el panel en su ventana de navegador",
    "Show a page in the dashboard tab you have open": "Mostrar una página en la pestaña del panel que tienes abierta",
    "Let a card switch the page of the dashboard tab you have open": "Permitir que una tarjeta cambie la página de la pestaña del panel que tienes abierta",
    "Read leads, or add one": "Leer los leads, o agregar uno",
    "Draft a first answer to a lead for you to approve": "Redactar una primera respuesta a un lead para que la apruebes",
    "Read brand mentions": "Leer las menciones de marca",
    "Propose a term to watch (off until you turn it on)": "Proponer un término para vigilar (desactivado hasta que lo actives)",
    "Search for new mentions (free sources only)": "Buscar menciones nuevas (solo en fuentes gratuitas)",
    "Sort a mention, note it, or draft a reply for you to copy": "Clasificar una mención, anotarla o redactar una respuesta para que la copies",
    "Make the person behind a mention a lead": "Convertir en lead a la persona detrás de una mención",
    "Read social playbooks and posts": "Leer las guías y publicaciones de redes sociales",
    "Read one social playbook": "Leer una guía de redes sociales",
    "Draft a social post for you to approve": "Redactar una publicación para redes para que la apruebes",
    "Record that a post you approved went out": "Registrar que una publicación que aprobaste ya salió",

    // ── 0.5 · Del servidor: cómo corregir los registros de correo (sellbird/deliverability.py) ──
    "Add the MX records your mail provider lists for this domain (Google Workspace, Microsoft 365 or your host), at your domain provider.": "Agrega, donde tu proveedor de dominio, los registros MX que tu proveedor de correo indica para este dominio (Google Workspace, Microsoft 365 o tu hosting).",
    "Keep one SPF record: put every include in a single v=spf1 line and delete the others.": "Deja un solo registro SPF: pon todos los include en una sola línea v=spf1 y borra los demás.",
    "Change the ending of the SPF record to ~all.": "Cambia el final del registro SPF por ~all.",
    "Remove the includes for services that no longer send mail for this domain.": "Quita los include de los servicios que ya no envían correo por este dominio.",
    "End the SPF record with ~all.": "Termina el registro SPF con ~all.",
    "Turn on DKIM signing in your mail provider's admin console and add the TXT record it shows you. If it uses its own selector, set channels.email.warmup.dkim_selector.": "Activa la firma DKIM en la consola de administración de tu proveedor de correo y agrega el registro TXT que te muestra. Si usa un selector propio, define channels.email.warmup.dkim_selector.",
    "Add p=none to the DMARC record.": "Agrega p=none al registro DMARC.",
    "Nothing to do while warming. Later, change p=none to p=quarantine.": "No hay nada que hacer durante el calentamiento. Más adelante, cambia p=none por p=quarantine."
  };

  // Mismo texto en inglés, distinto sentido según dónde aparece.
  var CTX = [
    ['.chip', {"in": "entrada", "out": "salida", "cached": "en caché", "calls": "llamadas"}],
    ['.subhead', {"Sending": "Envío"}],
    ['#conversations-list .segmented', {"All": "Todas", "Open": "Abiertas", "Closed": "Cerradas",
      "Needs you": "Requieren tu atención", "Awaiting reply": "Esperando respuesta"}],
    ['#contact-filters', {"Contacted": "Contactados", "Replied": "Respondieron", "Closed out": "Descartados"}],
    ['.legend-key, .campaign-legend', {"Contacted": "Contactados", "Replied": "Respondieron",
      "Interested": "Interesados", "Ready to meet": "Listos para reunión", "Closed out": "Descartados",
      "Confirmed": "Confirmadas", "Waiting on you": "Esperan por ti", "Turned off": "Desactivadas"}],
    ['.step-label', {"Sent": "Enviados"}],
    ['.prov-card', {"ready": "lista"}],
    // 0.5
    ['.funnel', {"Emailed": "Con correo enviado", "Replied": "Respondieron", "Meeting": "Con reunión"}],
    ['.btn, .linkq', {"Open": "Abrir", "Set up": "Configurar"}],
    ['.sec > h2', {"Open": "Abiertos"}]
  ];
  var CTX_KEYS = {};
  CTX.forEach(function (c) { for (var k in c[1]) CTX_KEYS[k] = true; });

  // Lo único que se traduce dentro de una zona de datos.
  var SAFE = {
    "(no subject)": "(sin asunto)",
    "(main mailbox)": "(buzón principal)",
    "Untitled Campaign": "Campaña sin título",
    "Untitled": "Sin título",
    "Unknown": "Desconocido"
  };

  // ───────────────────────── 2. Reglas ─────────────────────────

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function pl(n, one, many) { return n + ' ' + (Number(n) === 1 ? one : many); }
  function lowerFirst(s) { return s.charAt(0).toLowerCase() + s.slice(1); }
  function upperFirst(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  // Traducción, o el mismo texto si no hay.
  function T(s) { var r = traducir(s); return r === null ? s : r; }
  // Para etiquetas que la app pasa a minúsculas ("not interested").
  function Tl(s) {
    var r = traducir(s);
    if (r !== null) return r;
    r = traducir(upperFirst(s));
    return r === null ? s : lowerFirst(r);
  }


  // ── Ayudas de la versión 0.5 ──
  // El nombre del agente dentro de una frase ("Your agent" es el nombre por defecto).
  function ag(s) { return s === 'Your agent' ? 'tu agente' : s; }
  function Ag(s) { return s === 'Your agent' ? 'Tu agente' : s; }
  // Tiempo relativo dentro de una frase: "hace 5 min", "ayer", "el 13 nov".
  function rel(s) { var t = T(s); return t === s ? 'el ' + s : lowerFirst(t); }
  // "the last 30 days" / "all time".
  function rango(s) {
    var m = /^the last (\d+) days$/.exec(s);
    return m ? 'los últimos ' + m[1] + ' días' : 'todo el historial';
  }
  // Etapas del embudo: llegan como etiqueta ("Meeting booked") o como clave ("meeting booked").
  var ETAPAS = {'new': 'Nuevo', 'talking': 'En conversación', 'meeting booked': 'Reunión agendada',
    'proposal': 'Propuesta', 'won': 'Ganada', 'lost': 'Perdida'};
  function etapa(s) { var k = String(s).toLowerCase(); return has(ETAPAS, k) ? ETAPAS[k] : s; }
  function quien(s) { return s === 'you' ? 'ti' : s === 'your agent' ? 'tu agente' : s; }
  // "found 3 people, wrote 5 emails and sent 2 emails you approved".
  function hechos(s) {
    var partes = s.split(/, | and /).map(function (p) {
      var x;
      if ((x = /^found (\d+) (?:person|people)$/.exec(p))) return 'encontró ' + pl(x[1], 'persona', 'personas');
      if ((x = /^wrote (\d+) emails?$/.exec(p))) return 'escribió ' + pl(x[1], 'correo', 'correos');
      if ((x = /^sent (\d+) emails? you approved$/.exec(p))) return 'envió ' + pl(x[1], 'correo que aprobaste', 'correos que aprobaste');
      return p;
    });
    var ultimo = partes.pop();
    return partes.length ? partes.join(', ') + ' y ' + ultimo : ultimo;
  }
  // Lo que hay en un día del calendario: "3 emails scheduled", "Pat Example meeting".
  function enElDia(p) {
    var x;
    if ((x = /^(\d+) emails? (waiting for you|scheduled|sent)$/.exec(p))) {
      var uno = Number(x[1]) === 1;
      return pl(x[1], 'correo', 'correos') + ' ' + {'waiting for you': uno ? 'que espera por ti' : 'que esperan por ti',
        'scheduled': uno ? 'programado' : 'programados', 'sent': uno ? 'enviado' : 'enviados'}[x[2]];
    }
    if ((x = /^(\d+) repl(?:y|ies) new conversations$/.exec(p))) return pl(x[1], 'respuesta', 'respuestas') + ' (conversaciones nuevas)';
    if ((x = /^(.*) meeting$/.exec(p))) return 'reunión con ' + x[1];
    return p;
  }

  var DIAS = /^(lunes|martes|miércoles|jueves|viernes|sábado|domingo), /;

  var RULES = [
    // ── Tiempos relativos ──
    [/^in (\d+)m$/, function (m) { return 'en ' + m[1] + ' min'; }],
    [/^in (\d+)h$/, function (m) { return 'en ' + m[1] + ' h'; }],
    [/^(\d+)m ago$/, function (m) { return 'hace ' + m[1] + ' min'; }],
    [/^(\d+)h ago$/, function (m) { return 'hace ' + m[1] + ' h'; }],
    // 0.5 · Calendario: lo que lee el lector de pantalla en cada día del mes.
    [/^((?:lunes|martes|miércoles|jueves|viernes|sábado|domingo), \d+ de [a-zé]+)(, nothing|, .*)$/, function (m) {
      return upperFirst(m[1]) + (m[2] === ', nothing' ? ', nada' : ', ' + m[2].slice(2).split(', ').map(enElDia).join(', '));
    }],
    [DIAS, function (m) { return upperFirst(m.input); }],

    // ── Bloqueo y errores ──
    [/^The dashboard server can't use its token file, so it is refusing every request\.\s*(.*)$/, function (m) {
      return 'El servidor del panel no puede usar su archivo de token, así que está rechazando todas las solicitudes.' + (m[1] ? ' ' + m[1] : '');
    }],
    [/^The dashboard hit an error reading Sellbird's data: (.*)$/, function (m) {
      return 'El panel tuvo un error al leer los datos de Sellbird: ' + m[1];
    }],
    [/^Export failed \(HTTP (\d+)\)$/, function (m) { return 'La exportación falló (HTTP ' + m[1] + ')'; }],

    // ── Hoy: estado en vivo ──
    [/^Updated (.*) · refreshes every 10 seconds$/, function (m) {
      return 'Actualizado a las ' + m[1] + ' · se actualiza cada 10 segundos';
    }],
    [/^Searching for businesses \((.*)\)$/, function (m) { return 'Buscando negocios (' + m[1] + ')'; }],
    [/^about (\d+) min left$/, function (m) { return 'faltan unos ' + m[1] + ' min'; }],
    [/^(.*) stopped before finishing\.$/, function (m) {
      return 'Se detuvo antes de terminar: ' + m[1].split(', ').map(T).join(', ') + '.';
    }],
    [/^Cost so far \$(.*)$/, function (m) { return 'Costo hasta ahora: $' + m[1]; }],
    [/^(\d+) businesses found$/, function (m) { return pl(m[1], 'negocio encontrado', 'negocios encontrados'); }],
    [/^(\d+) of (\d+) read$/, function (m) { return m[1] + ' de ' + m[2] + ' leídos'; }],
    [/^(\d+) have no website \(skipped\)$/, function (m) { return m[1] + ' sin sitio web (omitidos)'; }],
    [/^(\d+) of (\d+) checked$/, function (m) { return m[1] + ' de ' + m[2] + ' revisados'; }],
    [/^(\d+) emails found$/, function (m) { return pl(m[1], 'correo encontrado', 'correos encontrados'); }],
    [/^(\d+) verified$/, function (m) { return pl(m[1], 'verificado', 'verificados'); }],
    [/^(\d+) risky$/, function (m) { return pl(m[1], 'riesgoso', 'riesgosos'); }],
    [/^(\d+) not confirmed$/, function (m) { return m[1] + ' sin confirmar'; }],
    [/^(\d+) bad$/, function (m) { return pl(m[1], 'malo', 'malos'); }],
    [/^(\d+) written$/, function (m) { return pl(m[1], 'escrito', 'escritos'); }],
    [/^(\d+) of (\d+) sent$/, function (m) { return m[1] + ' de ' + m[2] + ' enviados'; }],
    [/^(\d+) replies$/, function (m) { return pl(m[1], 'respuesta', 'respuestas'); }],
    [/^Review the (\d+) draft\(s\) waiting in the Outbox\.$/, function (m) {
      return 'Revisa los borradores que esperan en la Bandeja de salida (' + m[1] + ').';
    }],
    [/^Open Campaigns and send the (\d+) unsent email\(s\)\.$/, function (m) {
      return 'Abre Campañas y envía los correos sin enviar (' + m[1] + ').';
    }],
    [/^Find emails for the (\d+) businesses not checked yet\.$/, function (m) {
      return 'Busca correos para los ' + m[1] + ' negocios que faltan por revisar.';
    }],
    [/^Write first emails for (\d+) more contact\(s\)\.$/, function (m) {
      return 'Escribe los primeros correos para ' + m[1] + ' contacto(s) más.';
    }],

    // ── Hoy: indicadores, ejecuciones, lista de comprobación ──
    [/^(\d+) to approve$/, function (m) { return m[1] + ' por aprobar'; }],
    [/^(\d+) handed to you$/, function (m) { return pl(m[1], 'traspasada a ti', 'traspasadas a ti'); }],
    [/^(\d+) records$/, function (m) { return pl(m[1], 'registro', 'registros'); }],
    [/^(\d+) of (\d+) done$/, function (m) { return m[1] + ' de ' + m[2] + ' listos'; }],
    [/^(\d+) optional$/, function (m) { return pl(m[1], 'opcional', 'opcionales'); }],
    [/^Email provider configured \((.*)\)$/, function (m) { return 'Proveedor de correo configurado (' + m[1] + ')'; }],
    [/^Sellbird configured \((.*)\)$/, function (m) { return 'Sellbird configurado (' + m[1] + ')'; }],

    // ── Hoy: cola (sellbird/dashboard.py) ──
    [/^(Codex|Sellbird's model) is paused, so Sellbird is waiting$/, function (m) {
      return (m[1] === 'Codex' ? 'Codex' : 'El modelo de Sellbird') + ' está en pausa, así que Sellbird está esperando';
    }],
    [/^(.*) Replies and queued emails are untouched; Sellbird resumes once it's fixed\. sellbird status --check says what's wrong\.$/, function (m) {
      return T(m[1]) + ' Las respuestas y los correos en cola no se tocan; Sellbird se reanuda cuando se arregle. sellbird status --check dice qué está fallando.';
    }],
    [/^(.*)\. Fix the file, or clear writer\.email_rules to use Sellbird's built-in rules\.$/, function (m) {
      return m[1] + '. Corrige el archivo, o borra writer.email_rules para usar las reglas propias de Sellbird.';
    }],
    [/^(.*)\. Fix the file, or clear channels\.email\.signature\.logo to send plain text\. (\d+) emails? (?:is|are) waiting\.$/, function (m) {
      return m[1] + '. Corrige el archivo, o borra channels.email.signature.logo para enviar texto sin formato. ' +
        pl(m[2], 'correo está esperando', 'correos están esperando') + '.';
    }],
    [/^(.*)\. (Sellbird tries again every cycle; if this lasts, check the log\.|Run `sellbird (?:gmail|microsoft) auth` to sign in again\.|The mailbox got more mail .* archive old mail\.) (\d+) emails? (?:is|are) waiting: replies are read first, so an opt-out stops its follow-up before anything goes\. Held since (.*) UTC\.$/, function (m) {
      return upperFirst(T(m[1])) + '. ' + T(m[2]) + ' ' + pl(m[3], 'correo está esperando', 'correos están esperando') +
        ': las respuestas se leen primero, para que una baja detenga su seguimiento antes de que salga algo. Retenido desde ' + m[4] + ' UTC.';
    }],
    [/^(.*)\. Nothing will go out until you resume it\.$/, function (m) {
      return upperFirst(T(m[1])) + '. No saldrá nada hasta que reanudes los envíos.';
    }],
    [/^(\d+) signals? waiting for your confirmation$/, function (m) {
      return pl(m[1], 'señal espera tu confirmación', 'señales esperan tu confirmación');
    }],
    [/^(\d+) compan(?:y|ies) not looked at yet$/, function (m) {
      return pl(m[1], 'empresa sin revisar todavía', 'empresas sin revisar todavía');
    }],
    [/^(\d+) conversations? needs? you$/, function (m) {
      return pl(m[1], 'conversación requiere tu atención', 'conversaciones requieren tu atención');
    }],
    [/^(\d+) emails? waiting for approval$/, function (m) {
      return pl(m[1], 'correo espera aprobación', 'correos esperan aprobación');
    }],
    [/^(\d+) live conversations?$/, function (m) { return pl(m[1], 'conversación activa', 'conversaciones activas'); }],

    // ── Actividad ──
    [/^Found (\d+) new contacts?$/, function (m) {
      return Number(m[1]) === 1 ? 'Encontró 1 contacto nuevo' : 'Encontró ' + m[1] + ' contactos nuevos';
    }],
    [/^Wrote “(.*)” for (\d+) contacts?$/, function (m) {
      return 'Escribió “' + m[1] + '” para ' + pl(m[2], 'contacto', 'contactos');
    }],
    [/^Couldn’t write for some contacts in “(.*)”$/, function (m) {
      return 'No se pudo escribir para algunos contactos de “' + m[1] + '”';
    }],
    [/^Queued (\d+) emails? from “(.*)”( · .*)?$/, function (m) {
      return 'Puso en cola ' + pl(m[1], 'correo', 'correos') + ' de “' + m[2] + '”' + (m[3] || '');
    }],
    [/^Sent “(.*)” to Instantly · (\d+) leads?$/, function (m) {
      return 'Envió “' + m[1] + '” a Instantly · ' + pl(m[2], 'lead', 'leads');
    }],
    [/^Sent a reply to (.*)$/, function (m) { return 'Envió una respuesta a ' + m[1]; }],
    [/^Sent email (\S+) to (.*)$/, function (m) { return 'Envió el correo ' + m[1] + ' a ' + m[2]; }],
    [/^Answered (.*?)(?: · (.*))?$/, function (m) {
      return 'Le respondió a ' + m[1] + (m[2] ? ' · ' + Tl(m[2]) : '');
    }],
    [/^Drafted a reply to (.*?)(?: · (.*))?$/, function (m) {
      return 'Redactó una respuesta para ' + m[1] + (m[2] ? ' · ' + Tl(m[2]) : '');
    }],
    [/^(.*) wrote again after opting out · no reply sent$/, function (m) {
      return m[1] + ' volvió a escribir después de darse de baja · no se envió respuesta';
    }],
    [/^You undid (.*)’s opt-out$/, function (m) { return 'Deshiciste la baja de ' + T(m[1]); }],
    [/^You undid an opt-out (.*)$/, function (m) { return 'Deshiciste una baja ' + T(m[1]); }],
    [/^(\S+) opted out( · .*)?$/, function (m) { return m[1] + ' se dio de baja' + (m[2] || ''); }],
    [/^Flagged (.*?) for you( · .*)?$/, function (m) { return 'Marcó a ' + m[1] + ' para que lo revises' + (m[2] || ''); }],
    [/^Email to (.*) bounced$/, function (m) { return 'El correo a ' + m[1] + ' rebotó'; }],
    [/^Heartbeat: (.*)$/, function (m) { return 'Ciclo automático: ' + m[1]; }],

    // ── Señales ──
    [/^Confirm all (\d+)$/, function (m) { return Number(m[1]) === 1 ? 'Confirmar 1' : 'Confirmar las ' + m[1]; }],
    [/^Skip all (\d+)$/, function (m) { return Number(m[1]) === 1 ? 'Omitir 1' : 'Omitir las ' + m[1]; }],
    [/^seen on (\d+) compan(?:y|ies) so far$/, function (m) {
      return 'vista en ' + pl(m[1], 'empresa', 'empresas') + ' hasta ahora';
    }],
    [/^only recorded above (\d+)% confidence$/, function (m) {
      return 'solo se registra con más de ' + m[1] + '% de confianza';
    }],
    [/^Confirmed (\d+) signals? — Sellbird will collect (?:it|them) from now on\.$/, function (m) {
      return Number(m[1]) === 1
        ? 'Se confirmó 1 señal — Sellbird la recolectará de ahora en adelante.'
        : 'Se confirmaron ' + m[1] + ' señales — Sellbird las recolectará de ahora en adelante.';
    }],
    [/^(\d+) signals? turned off\.$/, function (m) {
      return pl(m[1], 'señal desactivada', 'señales desactivadas') + '.';
    }],
    [/^invalid status: (.*)$/, function (m) { return 'estado no válido: ' + m[1]; }],
    [/^Showing (\d+)–(\d+) of (\d+)$/, function (m) { return 'Mostrando ' + m[1] + '–' + m[2] + ' de ' + m[3]; }],

    // ── Descubrir ──
    [/^(.*) in \.env$/, function (m) { return m[1] + ' en .env'; }],
    [/^(\d+) quer(?:y|ies)$/, function (m) { return pl(m[1], 'consulta', 'consultas'); }],
    [/^cap is \$(.*)$/, function (m) { return 'el tope es $' + m[1]; }],
    [/^… and (\d+) more$/, function (m) { return '… y ' + m[1] + ' más'; }],
    [/^Run — spend up to \$(.*)$/, function (m) { return 'Ejecutar — gastar hasta $' + m[1]; }],
    [/^Discovery started — (\d+) queries\.$/, function (m) {
      return 'El descubrimiento empezó — ' + pl(m[1], 'consulta', 'consultas') + '.';
    }],
    [/^Reading (\d+) websites\.$/, function (m) { return 'Leyendo ' + pl(m[1], 'sitio web', 'sitios web') + '.'; }],
    [/^Stopped early: (.*)$/, function (m) { return 'Se detuvo antes de tiempo: ' + m[1]; }],
    [/^unknown provider (.*)$/, function (m) { return 'proveedor desconocido: ' + m[1]; }],

    // ── Configuración y Controles ──
    [/^started (.*)$/, function (m) { return 'inició: ' + m[1]; }],
    [/^API returned (\d+)\. Check your key\.$/, function (m) { return 'La API devolvió ' + m[1] + '. Revisa tu llave.'; }],
    [/^Connection failed: (.*)$/, function (m) { return 'La conexión falló: ' + m[1]; }],
    [/^Failed to start Sellbird: (.*)$/, function (m) { return 'No se pudo iniciar Sellbird: ' + m[1]; }],
    [/^Couldn't stop Sellbird \(pid (\d+)\)\. Stop it where it was started\.$/, function (m) {
      return 'No se pudo detener Sellbird (pid ' + m[1] + '). Detenlo desde donde se inició.';
    }],
    [/^(\S+) must be text\.$/, function (m) { return m[1] + ' debe ser texto.'; }],
    [/^(\S+) must be a number\.$/, function (m) { return m[1] + ' debe ser un número.'; }],
    [/^(\S+) is invalid\.$/, function (m) { return m[1] + ' no es válido.'; }],

    // ── Uso ──
    [/^(Claude|Codex) calls today$/, function (m) { return 'Llamadas de ' + m[1] + ' hoy'; }],
    [/^(Quota unavailable: .*\)\.) Until it can, budgets count Sellbird's own calls\.$/, function (m) {
      return T(m[1]) + ' Mientras tanto, los presupuestos cuentan las llamadas del propio Sellbird.';
    }],
    [/^resets (.*)$/, function (m) { return 'se restablece: ' + m[1]; }],
    [/^last (\d+) days$/, function (m) { return Number(m[1]) === 1 ? 'último día' : 'últimos ' + m[1] + ' días'; }],
    [/^peak (.*)$/, function (m) { return 'pico ' + m[1]; }],
    [/^(\S+): (\S+) out, (\d+) calls$/, function (m) {
      return m[1] + ': ' + m[2] + ' de salida, ' + pl(m[3], 'llamada', 'llamadas');
    }],
    [/^Email (verified|catch-all|unverified|invalid)$/, function (m) {
      return 'Correo ' + {verified: 'verificado', 'catch-all': 'catch-all', unverified: 'sin verificar', invalid: 'inválido'}[m[1]];
    }],

    // ── Bandeja de salida ──
    [/^Approve all (\d+)$/, function (m) { return Number(m[1]) === 1 ? 'Aprobar 1' : 'Aprobar los ' + m[1]; }],
    [/^(.*)\. Approved mail stays queued until you resume\.$/, function (m) {
      return upperFirst(T(m[1])) + '. El correo aprobado queda en cola hasta que reanudes.';
    }],
    [/^(.*)\. Resume it on the Outbox tab\.$/, function (m) {
      return T(m[1]) + '. Reanúdalos en la pestaña Bandeja de salida.';
    }],
    [/^Sellbird sends email on its own\. It holds anything that links to a site that isn’t yours or quotes its own instructions; those wait here(?: \((\d+) now\))?\.$/, function (m) {
      return 'Sellbird envía los correos por su cuenta. Retiene todo lo que enlace a un sitio que no es tuyo o que cite sus propias instrucciones; esos esperan aquí' +
        (m[1] ? ' (' + m[1] + ' ahora)' : '') + '.';
    }],
    [/^Sending mode: (Autopilot|Approval)$/, function (m) { return 'Modo de envío: ' + T(m[1]); }],
    [/^\(the default\): every email Sellbird writes, first emails, follow-ups and replies, waits in the Outbox until you approve it\.( On Instantly, which can’t hold single emails, that means campaigns aren’t deployed\.)?$/, function (m) {
      return '(por defecto): todo correo que Sellbird escribe —primeros correos, seguimientos y respuestas— espera en la Bandeja de salida hasta que lo apruebes.' +
        (m[1] ? ' En Instantly, que no puede retener correos individuales, eso significa que las campañas no se despliegan.' : '');
    }],
    [/^Counted as yours: (.*?)(?:; your booking page (.*))?\. Add others under$/, function (m) {
      return 'Se cuentan como tuyos: ' + T(m[1]) + (m[2] ? '; tu página de agendamiento ' + m[2] : '') + '. Agrega otros en';
    }],
    [/^Turning it off works at once: emails autopilot approved that haven’t gone out come back to the Outbox\.( Campaigns already on Instantly keep running until you pause them there\.)?$/, function (m) {
      return 'Desactivarlo tiene efecto de inmediato: los correos que el piloto automático aprobó y no han salido vuelven a la Bandeja de salida.' +
        (m[1] ? ' Las campañas que ya están en Instantly siguen corriendo hasta que las pauses allá.' : '');
    }],
    [/^Campaigns already on Instantly keep running until you pause them there\.$/, function () {
      return 'Las campañas que ya están en Instantly siguen corriendo hasta que las pauses allá.';
    }],
    [/^On Instantly, which can’t hold single emails, that means campaigns aren’t deployed\.$/, function () {
      return 'En Instantly, que no puede retener correos individuales, eso significa que las campañas no se despliegan.';
    }],
    [/^Autopilot is off\. Every email waits for you(?:; (\d+) queued by autopilot came back to the Outbox)?\.( Campaigns already on Instantly keep running: pause them in Instantly\.)?$/, function (m) {
      return 'El piloto automático quedó desactivado. Todos los correos esperan por ti' +
        (m[1] ? '; ' + m[1] + ' que el piloto automático había puesto en cola volvieron a la Bandeja de salida' : '') + '.' +
        (m[2] ? ' Las campañas que ya están en Instantly siguen corriendo: páusalas en Instantly.' : '');
    }],
    [/^Email (\S+)$/, function (m) { return /^\d+$|^\?$/.test(m[1]) ? 'Correo ' + m[1] : null; }],
    [/^sends (.*)$/, function (m) { return 'se envía: ' + m[1]; }],
    [/^score (\d+)$/, function (m) { return 'puntaje ' + m[1]; }],
    [/^(.*)\. Read it before approving: text from a website or an email can try to steer what Sellbird writes\.$/, function (m) {
      return m[1] + '. Léelo antes de aprobarlo: el texto de un sitio web o de un correo puede intentar manipular lo que escribe Sellbird.';
    }],
    [/^(\d+) of (\d+)$/, function (m) { return m[1] + ' de ' + m[2]; }],
    [/^Approved (\d+) email\(s\)\.(?: (\d+) Sellbird held (?:is|are) left for you to read and approve one by one\.)?$/, function (m) {
      return 'Se aprobaron ' + m[1] + ' correo(s).' + (m[2]
        ? ' ' + pl(m[2], 'que Sellbird retuvo queda', 'que Sellbird retuvo quedan') + ' para que los leas y apruebes uno por uno.' : '');
    }],
    [/^The sender would hold this: the email (.*)$/, function (m) { return 'El envío retendría esto: el correo ' + m[1]; }],
    [/^The sender would have blocked this: (.*)$/, function (m) { return 'El envío habría bloqueado esto: ' + m[1]; }],
    [/^Type (.*) to confirm$/, function (m) { return 'Escribe ' + m[1] + ' para confirmar'; }],

    // ── Empresas ──
    [/^(\d+)–(\d+) of (\d+) compan(?:y|ies)$/, function (m) {
      return m[1] + '–' + m[2] + ' de ' + pl(m[3], 'empresa', 'empresas');
    }],
    [/^Page (\d+) of (\d+)$/, function (m) { return 'Página ' + m[1] + ' de ' + m[2]; }],
    [/^Fit (\d+) \/ 100$/, function (m) { return 'Afinidad ' + m[1] + ' / 100'; }],
    [/^Found via ([^;·]+)(?:; (.*))?$/, function (m) {
      return 'Encontrada por ' + m[1] + (m[2] ? '; ' + T(m[2]) : '');
    }],
    [/^decision maker: (.*)$/, function (m) { return 'decisor: ' + m[1]; }],
    [/^hiring: (.*)$/, function (m) { return 'contratando: ' + m[1]; }],
    [/^Approved by you; first send due (.*)$/, function (m) { return 'Aprobado por ti; el primer envío sale el ' + m[1]; }],
    [/^(Only a risky \(catch-all\) email, .* later\.|Website read, but no named person or usable email on it\.|Website read; Sellbird hasn't looked for contacts here yet\.) Contact form available\.$/, function (m) {
      return T(m[1]) + ' Hay formulario de contacto.';
    }],
    [/^Found (.*), but no valid email \(address guessed or rejected by the verifier\)\. Try phone, LinkedIn or a contact database\.( Contact form available\.)?$/, function (m) {
      return 'Se encontró ' + m[1] + ', pero sin correo válido (dirección supuesta o rechazada por el verificador). Prueba por teléfono, LinkedIn o una base de datos de contactos.' +
        (m[2] ? ' Hay formulario de contacto.' : '');
    }],

    // ── Contactos ──
    [/^(\d+) of (\d+) contacts$/, function (m) { return m[1] + ' de ' + pl(m[2], 'contacto', 'contactos'); }],
    [/^Why Sellbird stopped emailing (.*)$/, function (m) { return 'Por qué Sellbird dejó de escribirle a ' + m[1]; }],
    [/^Opt-out history for (.*)$/, function (m) { return 'Historial de baja de ' + m[1]; }],
    [/^Not opted out now \((.*)\)\.$/, function (m) { return 'Ahora no está de baja (' + lowerFirst(T(m[1])) + ').'; }],

    // ── Campañas ──
    [/^I already emailed (.*) myself$/, function (m) { return 'Ya le escribí yo a ' + m[1]; }],
    [/^(\d+) days after the last$/, function (m) { return pl(m[1], 'día después del anterior', 'días después del anterior'); }],
    [/^(\d+) prospects?$/, function (m) { return pl(m[1], 'prospecto', 'prospectos'); }],
    [/^(\d+) emails$/, function (m) { return pl(m[1], 'correo', 'correos'); }],
    [/^Created (.*)$/, function (m) { return 'Creada: ' + T(m[1]); }],

    // ── Buzones ──
    [/^Open (\S+@\S+|main mailbox)$/, function (m) { return 'Abrir ' + T(m[1]); }],
    [/^Each inbox sends up to (\d+) cold emails a day\. Two inboxes, twice as many, all under your daily total of (\d+)\.$/, function (m) {
      return 'Cada buzón envía hasta ' + m[1] + ' correos en frío al día. Con dos buzones, el doble; todo dentro de tu total diario de ' + m[2] + '.';
    }],
    [/^(.*), and (\d+) more$/, function (m) { return m[1] + ' y ' + m[2] + ' más'; }],
    [/^Sign in with (Google|Microsoft)$/, function (m) { return 'Iniciar sesión con ' + m[1]; }],
    [/^Default \((\d+)\)$/, function (m) { return 'Por defecto (' + m[1] + ')'; }],
    [/^A (.*) sign-in opens in the browser on the computer running Sellbird\. Sign in as the address above\.$/, function (m) {
      return 'Se abre un inicio de sesión de ' + m[1] + ' en el navegador del computador donde corre Sellbird. Inicia sesión con la dirección de arriba.';
    }],
    [/^A (Google|Microsoft) sign-in opened in your browser\. Sign in as your sending address and allow access\. This page updates when you're done\.$/, function (m) {
      return 'Se abrió un inicio de sesión de ' + m[1] + ' en tu navegador. Inicia sesión con tu dirección de envío y permite el acceso. Esta página se actualiza cuando termines.';
    }],
    [/^A (Google|Microsoft) sign-in opened in your browser\. Sign in as$/, function (m) {
      return 'Se abrió un inicio de sesión de ' + m[1] + ' en tu navegador. Inicia sesión como';
    }],
    [/^Connected (\S+)$/, function (m) { return 'Conectado: ' + m[1]; }],
    [/^It's connected, but the check failed: (.*)$/, function (m) { return 'Quedó conectado, pero la comprobación falló: ' + m[1]; }],
    [/^A cap is a whole number from 1 to (\d+), or null for the default\.$/, function (m) {
      return 'El tope es un número entero de 1 a ' + m[1] + ', o null para usar el valor por defecto.';
    }],
    [/^Couldn't check the connection \((.*)\)\.$/, function (m) { return 'No se pudo revisar la conexión (' + m[1] + ').'; }],
    [/^No connected inbox (\S+)\.$/, function (m) { return 'No hay un buzón conectado ' + m[1] + '.'; }],

    // ── Tu empresa ──
    [/^Pairs with: (.*)$/, function (m) { return 'Va con: ' + m[1]; }],
    [/^Sample for (.*) \(not saved, not sent\)$/, function (m) { return 'Muestra para ' + m[1] + ' (no se guarda ni se envía)'; }],
    [/^Couldn't save to (\S+): (.*)$/, function (m) { return 'No se pudo guardar en ' + m[1] + ': ' + m[2]; }],
    [/^Not saved: (.*)\.$/, function (m) { return 'No se guardó: ' + m[1] + '.'; }],
    [/^Couldn't save: (.*)$/, function (m) { return 'No se pudo guardar: ' + m[1]; }],
    [/^Couldn't read your config: (.*)$/, function (m) { return 'No se pudo leer tu configuración: ' + m[1]; }],
    [/^Couldn't read (\S+): (.*)$/, function (m) { return 'No se pudo leer ' + m[1] + ': ' + m[2]; }],

    // ══════════ Versión 0.5.0 ══════════

    // ── 0.5 · Agente: nombre, estado y registro ──
    [/^(.*?)(?: (is working|connected))?\. Open Your agent$/, function (m) {
      var todo = m[1] + (m[2] ? ' ' + m[2] : '');
      return (has(D, todo) ? D[todo] : m[2] ? Ag(m[1]) + ' ' + T(m[2]) : T(m[1])) + '. Abrir Tu agente';
    }],
    [/^Through its own key: (.*)$/, function (m) {
      var t = traducir(m[1], 1);
      return 'Con su propia llave: ' + (t === null ? m[1] : lowerFirst(t));
    }],
    [/^\((\d+) times\)$/, function (m) { return '(' + m[1] + ' veces)'; }],
    [/^Copied a prompt\. Paste it to (.*)\.$/, function (m) {
      return 'Se copió una instrucción. Pégasela a ' + ag(m[1]) + '.';
    }],
    [/^Couldn't copy\. The prompt: (.*)$/, function (m) { return 'No se pudo copiar. La instrucción: ' + m[1]; }],
    [/^What (.*) did here$/, function (m) { return 'Lo que hizo ' + ag(m[1]) + ' aquí'; }],
    [/^What (.*) did$/, function (m) { return 'Lo que hizo ' + ag(m[1]); }],
    [/^What (.*) can't do$/, function (m) { return 'Lo que ' + ag(m[1]) + ' no puede hacer'; }],
    [/^Nothing yet\. Everything (.*) does through Sellbird, and everything you decide, shows up here\.$/, function (m) {
      return 'Todavía nada. Todo lo que ' + ag(m[1]) + ' haga a través de Sellbird, y todo lo que tú decidas, aparece aquí.';
    }],
    [/^Nothing yet\. When (.*) writes or sends, it shows up here\.$/, function (m) {
      return 'Todavía nada. Cuando ' + ag(m[1]) + ' escriba o envíe algo, aparece aquí.';
    }],
    [/^Ask (.*) to change it$/, function (m) { return 'Pedirle a ' + ag(m[1]) + ' que lo cambie'; }],
    [/^Connect (.*), what it may do, everything it did, and the switch that cuts it off$/, function (m) {
      return 'Conecta a ' + ag(m[1]) + ', mira qué puede hacer, todo lo que hizo y el interruptor que le corta el acceso';
    }],
    [/^Connected to (.*)$/, function (m) { return 'Conectado a ' + ag(m[1]); }],

    // ── 0.5 · Actividad ──
    [/^(Moved|Your agent moved|You moved) (.*) to ([^·]*)$/, function (m) {
      var quien = m[2] === 'someone' ? 'alguien' : m[2];
      return {'Moved': 'Movió a ', 'Your agent moved': 'Tu agente movió a ', 'You moved': 'Moviste a '}[m[1]] +
        quien + ' a «' + etapa(m[3]) + '»';
    }],
    [/^(\d+) (new one|new ones) from (\d+) search(?:es)?$/, function (m) {
      return pl(m[1], 'nueva', 'nuevas') + ' en ' + pl(m[3], 'búsqueda', 'búsquedas');
    }],
    [/^(\d+) (source failed|sources failed)$/, function (m) { return pl(m[1], 'fuente falló', 'fuentes fallaron'); }],
    [/^(Your agent drafted|You drafted) (a social post|a text)$/, function (m) {
      return (m[1] === 'You drafted' ? 'Redactaste' : 'Tu agente redactó') +
        (m[2] === 'a text' ? ' un mensaje de texto' : ' una publicación para redes');
    }],
    [/^You turned a social playbook (on|off)$/, function (m) {
      return (m[1] === 'on' ? 'Activaste' : 'Desactivaste') + ' una guía de redes sociales';
    }],
    [/^(\d+) (queued text|queued texts) cancelled$/, function (m) {
      return pl(m[1], 'mensaje de texto en cola cancelado', 'mensajes de texto en cola cancelados');
    }],
    [/^(\d+) (queued email|queued emails) cancelled$/, function (m) {
      return pl(m[1], 'correo en cola cancelado', 'correos en cola cancelados');
    }],
    [/^You took Sellbird out of (.*)$/, function (m) { return 'Quitaste Sellbird de ' + T(m[1]); }],
    [/^You connected Sellbird to (.*)$/, function (m) { return 'Conectaste Sellbird a ' + T(m[1]); }],

    // ── 0.5 · Hoy ──
    [/^Updated (.*)\. Refreshes every 10 seconds\.$/, function (m) {
      return 'Actualizado a las ' + m[1] + '. Se actualiza cada 10 segundos.';
    }],
    [/^(?:((?:found|wrote|sent) .*?(?: you approved)?) in the last day\.|(is working; nothing new since yesterday\.|Nothing new since yesterday\.))(?: (.*))?$/, function (m) {
      return (m[2] ? T(m[2]) : hechos(m[1]) + ' en el último día.') + (m[3] ? ' ' + T(m[3]) : '');
    }],
    [/^(\d+) (email is|emails are) waiting for your OK\.$/, function (m) {
      return pl(m[1], 'correo espera tu aprobación', 'correos esperan tu aprobación') + '.';
    }],
    [/^(\d+) (thing needs|things need) you\.$/, function (m) {
      return pl(m[1], 'asunto requiere tu atención', 'asuntos requieren tu atención') + '.';
    }],
    [/^(\d+) need you$/, function (m) { return pl(m[1], 'requiere tu atención', 'requieren tu atención'); }],
    [/^(\d+) waiting$/, function (m) { return m[1] + ' en espera'; }],
    [/^(\d+) (more step|more steps) in Set up$/, function (m) {
      return pl(m[1], 'paso más', 'pasos más') + ' en Configuración';
    }],
    [/^Review (\d+) signals?$/, function (m) { return 'Revisar ' + pl(m[1], 'señal', 'señales'); }],
    [/^(\d) of 3 done$/, function (m) { return m[1] + ' de 3 listos'; }],

    // ── 0.5 · Señales y Buscar negocios ──
    [/^Confirmed (\d+) signals?\. Sellbird will collect (it|them) from now on\.$/, function (m) {
      return Number(m[1]) === 1
        ? 'Se confirmó 1 señal. Sellbird la recolectará de ahora en adelante.'
        : 'Se confirmaron ' + m[1] + ' señales. Sellbird las recolectará de ahora en adelante.';
    }],
    [/^Run, spend up to \$(.*)$/, function (m) { return 'Ejecutar, gastar hasta $' + m[1]; }],
    [/^(\d+) signals? to confirm$/, function (m) { return pl(m[1], 'señal por confirmar', 'señales por confirmar'); }],
    [/^(\d+) to confirm$/, function (m) { return m[1] + ' por confirmar'; }],
    [/^(\d+) on$/, function (m) { return pl(m[1], 'activa', 'activas'); }],
    [/^Looking for: (\d+) signals?$/, function (m) { return 'Se busca: ' + pl(m[1], 'señal', 'señales'); }],

    // ── 0.5 · Bandeja de salida ──
    [/^Cold emails are going out without (a postal address or a way to opt out|a postal address|a way to opt out)\. US law \(CAN-SPAM\) asks for both in every cold email\.$/, function (m) {
      return 'Están saliendo correos en frío sin ' + m[1].split(' or ').map(T).join(' ni ') +
        '. La ley de EE. UU. (CAN-SPAM) exige las dos cosas en cada correo en frío.';
    }],
    [/^(.*)\. Read it first: text from a website or an email can try to steer what Sellbird writes\.$/, function (m) {
      return T(m[1]) + '. Léelo primero: el texto de un sitio web o de un correo puede intentar manipular lo que escribe Sellbird.';
    }],
    [/^To (\S+@\S+)$/, function (m) { return 'Para ' + m[1]; }],
    [/^wrote (\d+) emails? that (?:is|are) waiting for you\. Each one says why that person, so you can decide in a minute\.$/, function (m) {
      return 'escribió ' + pl(m[1], 'correo que espera', 'correos que esperan') +
        ' por ti. Cada uno dice por qué esa persona, para que decidas en un minuto.';
    }],
    [/^Nothing is waiting for you\. (.*) adds drafts here as it writes them\.$/, function (m) {
      return 'Nada espera por ti. ' + Ag(m[1]) + ' agrega aquí los borradores a medida que los escribe.';
    }],
    [/^(.*)\. Resume it in the Outbox\.$/, function (m) { return T(m[1]) + '. Reanúdalos en la Bandeja de salida.'; }],

    // ── 0.5 · Personas ──
    [/^(\d+) (person|people)$/, function (m) { return pl(m[1], 'persona', 'personas'); }],
    [/^(\d+) (?:person|people)(?: at (\d+) compan(?:y|ies))?\. (?:(\d+) (?:is|are) talking to you\.|Nobody is talking to you yet\.)$/, function (m) {
      return pl(m[1], 'persona', 'personas') + (m[2] ? ' en ' + pl(m[2], 'empresa', 'empresas') : '') + '. ' +
        (m[3] ? pl(m[3], 'está conversando contigo', 'están conversando contigo') + '.' : 'Todavía nadie está conversando contigo.');
    }],
    [/^(.*) hasn't found anyone yet\.$/, function (m) { return Ag(m[1]) + ' todavía no ha encontrado a nadie.'; }],
    [/^Moved to (.*)\.$/, function (m) { return 'Se movió a «' + etapa(m[1]) + '».'; }],
    [/^A meeting is booked with (.*)\. Their follow-ups stop\. When is it\? Optional, for example 2026-03-10 15:00$/, function (m) {
      return 'Hay una reunión agendada con ' + m[1] + '. Sus seguimientos se detienen. ¿Cuándo es? Opcional, por ejemplo 2026-03-10 15:00';
    }],
    [/^Meeting recorded\.(?: (\d+) queued emails? cancelled\.| Follow-ups stop\.)$/, function (m) {
      return 'Reunión registrada.' + (m[1] ? ' ' + pl(m[1], 'correo en cola cancelado', 'correos en cola cancelados') + '.'
        : ' Los seguimientos se detienen.');
    }],
    [/^Move (.*) to a stage$/, function (m) { return 'Mover a ' + m[1] + ' a una etapa'; }],
    [/^Next: (.*)$/, function (m) { return 'Siguiente paso: ' + m[1]; }],
    [/^(?:Showing the first (\d+) of )?(\d+) of (\d+) people(\. Search to narrow it down\.)?$/, function (m) {
      return m[1]
        ? 'Mostrando las primeras ' + m[1] + ' de ' + m[2] + ' (de ' + m[3] + ' personas en total). Busca para acotar la lista.'
        : m[2] + ' de ' + pl(m[3], 'persona', 'personas');
    }],
    [/^(\d+) email$/, function (m) { return pl(m[1], 'correo', 'correos'); }],
    [/^(\d+) repl(?:y|ies)$/, function (m) { return pl(m[1], 'respuesta', 'respuestas'); }],

    // ── 0.5 · Calendario ──
    [/^(\d+) meetings?$/, function (m) { return pl(m[1], 'reunión', 'reuniones'); }],
    [/^(?:(\d+) meetings?|No meetings) (this week|this month)(?:, and (\d+) (email goes|emails go) out on schedule)?\.(?: (\d+) (email waits|emails wait) for your OK first\.)?$/, function (m) {
      var lapso = m[2] === 'this week' ? 'esta semana' : 'este mes';
      return (m[1] ? pl(m[1], 'reunión', 'reuniones') + ' ' + lapso : 'No hay reuniones ' + lapso) +
        (m[3] ? ', y ' + pl(m[3], 'correo sale', 'correos salen') + ' según lo programado' : '') + '.' +
        (m[5] ? ' ' + pl(m[5], 'correo espera', 'correos esperan') + ' primero tu aprobación.' : '');
    }],
    [/^Meeting, (.*)$/, function (m) { return 'Reunión, ' + m[1]; }],
    [/^(Previous|Next) (week|month)$/, function (m) {
      return (m[2] === 'week' ? 'Semana ' : 'Mes ') + (m[1] === 'Next' ? 'siguiente' : 'anterior');
    }],
    [/^(\d{1,2} [a-zñ.]+|[A-Z][a-z]{2} \d{1,2}) to (\d{1,2}(?: [a-zñ.]+)?|[A-Z][a-z]{2} \d{1,2}), (\d{4})$/, function (m) {
      return m[1] + ' al ' + m[2] + ' de ' + m[3];
    }],
    [/^(\d{1,2}:\d{2}) to (\d{1,2}:\d{2})$/, function (m) { return 'de ' + m[1] + ' a ' + m[2]; }],
    [/^(.*)\. Scheduled mail stays queued until you resume it\.$/, function (m) {
      return T(m[1]) + '. El correo programado queda en cola hasta que reanudes los envíos.';
    }],
    [/^\+(\d+) more$/, function (m) { return '+' + m[1] + ' más'; }],
    [/^Booked (.*)$/, function (m) { return 'Agendada ' + rel(m[1]); }],

    // ── 0.5 · Cifras ──
    [/^([\d.,]+)% reply rate$/, function (m) { return m[1] + '% de tasa de respuesta'; }],
    [/^(\d+) repl(?:y|ies) from (\d+) emails? in (the last \d+ days|all time)\.(?: Only (.*)\.)?$/, function (m) {
      return pl(m[1], 'respuesta', 'respuestas') + ' de ' + pl(m[2], 'correo', 'correos') + ' en ' + rango(m[3]) + '.' +
        (m[4] ? ' Solo ' + m[4] + '.' : '');
    }],
    [/^Nothing went out in (the last \d+ days|all time), so there is nothing to measure yet\.(?: Only (.*)\.)?$/, function (m) {
      return 'No salió nada en ' + rango(m[1]) + ', así que todavía no hay nada que medir.' + (m[2] ? ' Solo ' + m[2] + '.' : '');
    }],
    [/^(\d+)% of (.*)$/, function (m) {
      var paso = {found: 'los encontrados', emailed: 'los que recibieron correo', replied: 'los que respondieron', meeting: 'los que tienen reunión'};
      return m[1] + '% de ' + (has(paso, m[2]) ? paso[m[2]] : Tl(m[2]));
    }],
    [/^([^:]+): ([\d.,]+), (\d+)% of the step before$/, function (m) {
      return T(m[1]) + ': ' + m[2] + ', ' + m[3] + '% del paso anterior';
    }],
    [/^Nobody was found in (the last \d+ days|all time)( for this campaign)?, so there is no funnel yet\.$/, function (m) {
      return 'No se encontró a nadie en ' + rango(m[1]) + (m[2] ? ' para esta campaña' : '') + ', así que todavía no hay embudo.';
    }],
    [/^The people found in (the last \d+ days|all time)$/, function (m) { return 'Las personas encontradas en ' + rango(m[1]); }],
    [/^Sent and replies in (the last \d+ days|all time)(\. Open a campaign to see only its numbers\.|, by the inbox that sent them\.)$/, function (m) {
      return 'Enviados y respuestas en ' + rango(m[1]) +
        (m[2].charAt(0) === '.' ? '. Abre una campaña para ver solo sus cifras.' : ', según el buzón que los envió.');
    }],
    [/^None in the (\d+) days before either$/, function (m) { return 'Tampoco hubo en los ' + m[1] + ' días anteriores'; }],
    [/^Up from none in the (\d+) days before$/, function (m) { return 'Sube desde cero en los ' + m[1] + ' días anteriores'; }],
    [/^(Up from|Down from|Same as) ([\d.,]+)(?: the (\d+) days before)?$/, function (m) {
      return {'Up from': 'Sube desde ', 'Down from': 'Baja desde ', 'Same as': 'Igual que '}[m[1]] + m[2] +
        (m[3] ? ' en los ' + m[3] + ' días anteriores' : '');
    }],
    [/^([+−-]?\d+)% vs the (\d+) days before \((.*)\)$/, function (m) {
      return m[1] + '% frente a los ' + m[2] + ' días anteriores (' + m[3] + ')';
    }],
    [/^(\d+) days$/, function (m) { return pl(m[1], 'día', 'días'); }],
    [/^([\d.,]+) (person found|people found|email sent|emails sent|new conversation|new conversations|meeting booked|meetings booked) in (the last \d+ days|all time)\.$/, function (m) {
      var uno = m[1] === '1';
      var que = {person: ['persona encontrada', 'personas encontradas'], people: ['persona encontrada', 'personas encontradas'],
        email: ['correo enviado', 'correos enviados'], emails: ['correo enviado', 'correos enviados'],
        'new': ['conversación nueva', 'conversaciones nuevas'],
        meeting: ['reunión agendada', 'reuniones agendadas'], meetings: ['reunión agendada', 'reuniones agendadas']}[m[2].split(' ')[0]];
      return m[1] + ' ' + que[uno ? 0 : 1] + ' en ' + rango(m[3]) + '.';
    }],
    [/^(People found|Emails sent|Conversations|Meetings booked) over time$/, function (m) {
      return T(m[1]) + ' a lo largo del tiempo';
    }],
    [/^Week of (.*)$/, function (m) { return 'Semana del ' + m[1]; }],
    [/^(.*), (the last \d+ days|all time): (nothing shown|.*)\. Arrow keys read each point\.$/, function (m) {
      var series = m[3] === 'nothing shown' ? 'nada para mostrar' : m[3].split(', ').map(function (p) {
        var x = /^(.*) ([\d.,]+)$/.exec(p);
        return x ? T(x[1]) + ' ' + x[2] : p;
      }).join(', ');
      return T(m[1]) + ', ' + rango(m[2]) + ': ' + series + '. Las flechas del teclado leen cada punto.';
    }],

    // ── 0.5 · Todo lo que hace Sellbird y Configuración ──
    [/^(\d+) of (\d+) on$/, function (m) { return m[1] + ' de ' + m[2] + ' activas'; }],
    [/^(\d+) of (\d+) parts on$/, function (m) { return m[1] + ' de ' + m[2] + ' funciones activas'; }],
    [/^(\d+) of (\d+) parts of the suite on$/, function (m) { return m[1] + ' de ' + m[2] + ' funciones de la suite activas'; }],
    [/^(.*?)( and more)? waiting to be set up$/, function (m) {
      return 'Por configurar: ' + m[1].split(', ').map(T).join(', ') + (m[2] ? ' y más' : '');
    }],
    [/^(\d+) to go$/, function (m) { return Number(m[1]) === 1 ? 'falta 1' : 'faltan ' + m[1]; }],
    [/^(\d+) left to set up$/, function (m) { return (Number(m[1]) === 1 ? 'falta 1' : 'faltan ' + m[1]) + ' por configurar'; }],
    [/^(\d+) to finish$/, function (m) { return m[1] + ' por terminar'; }],
    [/^\. (\d+) (step is|steps are) left before it can send\.$/, function (m) {
      return '. ' + (Number(m[1]) === 1 ? 'Falta 1 paso' : 'Faltan ' + m[1] + ' pasos') + ' para que pueda enviar.';
    }],
    [/^(\d+) (found|so far|booked|watched|playbooks on)$/, function (m) {
      return m[1] + ' ' + {found: Number(m[1]) === 1 ? 'encontrada' : 'encontradas', 'so far': 'hasta ahora',
        booked: Number(m[1]) === 1 ? 'agendada' : 'agendadas', watched: Number(m[1]) === 1 ? 'vigilado' : 'vigilados',
        'playbooks on': Number(m[1]) === 1 ? 'guía activada' : 'guías activadas'}[m[2]];
    }],

    // ── 0.5 · Leads ──
    [/^(\d+) (person is|people are) waiting for an answer\.$/, function (m) {
      return pl(m[1], 'persona espera respuesta', 'personas esperan respuesta') + '.';
    }],
    [/^drafted (\d+) answers?; each waits for your OK\.$/, function (m) {
      return 'redactó ' + pl(m[1], 'respuesta', 'respuestas') + '; cada una espera tu aprobación.';
    }],
    [/^(?:Sellbird drafts a first answer to each lead, up to (\d+) a day|First answers are left to you or your agent)(, and every one waits for you, even on autopilot\.|, following your sending mode\.) Sellbird hosts no forms and needs no public address\.$/, function (m) {
      return (m[1] ? 'Sellbird redacta una primera respuesta para cada lead, hasta ' + m[1] + ' al día'
          : 'Las primeras respuestas quedan en tus manos o en las de tu agente') +
        (/autopilot/.test(m[2]) ? ', y cada una espera por ti, incluso con el piloto automático.' : ', según tu modo de envío.') +
        ' Sellbird no aloja formularios ni necesita una dirección pública.';
    }],
    [/^In your form tool's notification settings, send each submission to( that inbox\.)?(?: (Emails from .*))?$/, function (m) {
      return 'En los ajustes de notificaciones de tu herramienta de formularios, envía cada formulario diligenciado a' +
        (m[1] ? ' ese buzón.' : '') + (m[2] ? ' ' + T(m[2]) : '');
    }],
    [/^Emails from (.*) and other common form tools are recognised on their own\.$/, function (m) {
      return 'Los correos de ' + m[1] + ' y de otras herramientas de formularios comunes se reconocen solos.';
    }],
    [/^Or in (.*):$/, function (m) { return 'O en ' + m[1] + ':'; }],
    [/^It worked: a lead(?: from (.*))? arrived (.*)\.$/, function (m) {
      return 'Funcionó: llegó un lead' + (m[1] ? ' de ' + m[1] : '') + ' ' + rel(m[2]) + '.';
    }],
    [/^Saved\. Sellbird reads emails from (those senders|known form tools) as leads\.$/, function (m) {
      return 'Guardado. Sellbird lee como leads los correos de ' +
        (m[1] === 'those senders' ? 'esos remitentes' : 'las herramientas de formularios conocidas') + '.';
    }],

    // ── 0.5 · Menciones ──
    [/^watching "(.*)"$/, function (m) { return 'vigilando "' + m[1] + '"'; }],
    [/^found (.*)$/, function (m) { return 'encontrada ' + rel(m[1]); }],
    [/^Last checked (.*)\. Sellbird looks again every (\d+) hours while it runs\.$/, function (m) {
      return 'Última revisión: ' + rel(m[1]) + '. Sellbird vuelve a buscar cada ' + m[2] + ' horas mientras está en marcha.';
    }],
    [/^(?:Last checked (.*)\. )?Checked every (\d+) hours while Sellbird runs, for posts from the last (\d+) days\. Your agent can propose a term\. Only you can turn one on\.$/, function (m) {
      return (m[1] ? 'Última revisión: ' + rel(m[1]) + '. ' : '') + 'Se revisa cada ' + m[2] +
        ' horas mientras Sellbird está en marcha, buscando publicaciones de los últimos ' + m[3] +
        ' días. Tu agente puede proponer un término. Solo tú puedes activarlo.';
    }],
    [/^(\d+) mentions? found$/, function (m) { return pl(m[1], 'mención encontrada', 'menciones encontradas'); }],
    [/^(Free, no key|Free with your own Reddit app|Free with your own key \(about 100 searches a day\)|Serper: one credit a search\. TinyFish: free)\.( Needs| Add)?$/, function (m) {
      return {'Free, no key': 'Gratis, sin llave', 'Free with your own Reddit app': 'Gratis con tu propia aplicación de Reddit',
        'Free with your own key (about 100 searches a day)': 'Gratis con tu propia llave (unas 100 búsquedas al día)',
        'Serper: one credit a search. TinyFish: free': 'Serper: un crédito por búsqueda. TinyFish: gratis'}[m[1]] + '.' +
        (m[2] === ' Needs' ? ' Necesita' : m[2] === ' Add' ? ' Agrega' : '');
    }],
    [/^in (\S+) to use it\.$/, function (m) { return 'en ' + m[1] + ' para usarla.'; }],
    [/^(.*)\. The other sources still ran\.$/, function (m) { return m[1] + '. Las demás fuentes sí se ejecutaron.'; }],
    [/^(\d+) (new mention|new mentions) from (\d+) search(?:es)?(?:\. (.*))?\.$/, function (m) {
      return pl(m[1], 'mención nueva', 'menciones nuevas') + ' en ' + pl(m[3], 'búsqueda', 'búsquedas') +
        (m[4] ? '. ' + m[4] : '') + '.';
    }],

    // ── 0.5 · Redes sociales ──
    [/^(\d+)(?: of (\d+))? characters$/, function (m) { return m[1] + (m[2] ? ' de ' + m[2] : '') + ' caracteres'; }],

    // ── 0.5 · Mensajes de texto y consentimiento ──
    [/^in (\S+), after connecting Twilio\. Drafts can still be written and approved; nothing sends while it is off\.$/, function (m) {
      return 'en ' + m[1] + ', después de conectar Twilio. Los borradores se pueden seguir escribiendo y aprobando; no se envía nada mientras esté desactivado.';
    }],
    [/^(.*)\. Approved texts wait until it is\.$/, function (m) {
      return (m[1] ? upperFirst(T(m[1])) : '') + '. Los mensajes de texto aprobados esperan hasta que esté conectado.';
    }],
    [/^Held: (the consent check said no|.*)\.$/, function (m) { return 'Retenido: ' + T(m[1]) + '.'; }],
    [/^Approved\. (?:It waits: (.*)\.|It sends on the next cycle\.)$/, function (m) {
      return 'Aprobado. ' + (m[1] ? 'Queda en espera: ' + T(m[1]) + '.' : 'Se envía en el próximo ciclo.');
    }],
    [/^Added by ([^·]+)$/, function (m) { return 'Agregado por ' + quien(m[1]); }],
    [/^in (\S+?)\.(\))?$/, function (m) { return 'en ' + m[1] + '.' + (m[2] || ''); }],
    [/^Connected\. Texts go out as (your number|.*), on your own carrier registration\.$/, function (m) {
      return 'Conectado. Los mensajes de texto salen desde ' + T(m[1]) + ', con tu propio registro ante el operador.';
    }],
    [/^Twilio is (not connected|.*)\. Add the values to \.env yourself; never paste them into a chat\.$/, function (m) {
      return 'Twilio: ' + T(m[1]) + '. Agrega tú mismo los valores en .env; nunca los pegues en un chat.';
    }],
    [/^Nothing between (\S+) and (\S+), their time when Sellbird knows it, else yours\.$/, function (m) {
      return 'Nada entre las ' + m[1] + ' y las ' + m[2] + ', en la hora de la persona cuando Sellbird la conoce; si no, en la tuya.';
    }],
    [/^Recorded their yes for (.*)\.$/, function (m) { return 'Se registró su sí para ' + m[1] + '.'; }],
    [/^Recorded\. Nothing more goes to (.*) on that channel\.$/, function (m) {
      return 'Registrado. No se le envía nada más a ' + m[1] + ' por ese canal.';
    }],
    [/^(.*) will never be called or texted\.$/, function (m) {
      return 'A ' + m[1] + ' nunca se le llamará ni se le escribirá por mensaje de texto.';
    }],
    [/^(From|To) ([^·]{1,60})$/, function (m) {
      if (/[.:]$|: /.test(m[2])) return null;
      var x = /^(.*), by (Sellbird|your agent|you)$/.exec(m[2]);
      if (m[1] === 'From' && x) return 'Desde «' + etapa(x[1]) + '», por ' + quien(x[2]);
      return (m[1] === 'From' ? 'De ' : 'Para ') + m[2];
    }],
    [/^By (Sellbird|your agent|you)$/, function (m) { return 'Por ' + quien(m[1]); }],

    // ── 0.5 · Bajas y rebotes ──
    [/^(?:Showing the newest (\d+) of (\d+)(\. Export has all of them\.) )?Only you can take someone off this list\. Your agent cannot\.$/, function (m) {
      return (m[1] ? 'Mostrando los ' + m[1] + ' más recientes de ' + m[2] + '. La exportación los trae todos. ' : '') +
        'Solo tú puedes sacar a alguien de esta lista. Tu agente no puede.';
    }],
    [/^(.*) will never be emailed\.$/, function (m) { return 'A ' + m[1] + ' no se le escribirá nunca.'; }],
    [/^(.*) was already on the list\.$/, function (m) { return m[1] + ' ya estaba en la lista.'; }],

    // ── 0.5 · Límites y reglas ──
    [/^(.*)\. Nothing goes out until you turn it back on\. Only you can\.$/, function (m) {
      return upperFirst(T(m[1])) + '. No sale nada hasta que reactives los envíos. Solo tú puedes hacerlo.';
    }],
    [/^Their local time(, weekdays only)?\.$/, function (m) {
      return 'La hora local de la persona' + (m[1] ? ', solo entre semana' : '') + '.';
    }],
    [/^Sellbird does nothing in these hours, (.*)\.$/, function (m) {
      return 'Sellbird no hace nada en estas horas' + (m[1] ? ', ' + m[1] : '') + '.';
    }],

    // ── 0.5 · Tu agente ──
    [/^(?:Last call (.*)\. |It has not called yet\. )Cutting it off works at once and needs nothing from the agent\.$/, function (m) {
      return (m[1] ? 'Última llamada: ' + rel(m[1]) + '. ' : 'Todavía no ha hecho llamadas. ') +
        'Cortarle el acceso tiene efecto de inmediato y no necesita nada del agente.';
    }],
    [/^Since (.*)\. Signs itself out in (\d+) hours\.$/, function (m) {
      return 'Desde ' + rel(m[1]) + '. La sesión se cierra sola en ' + pl(m[2], 'hora', 'horas') + '.';
    }],
    [/^(This page can't check your agents\.|.*\.) Run$/, function (m) { return T(m[1]) + ' Ejecuta'; }],
    [/^Uses the Sellbird in (.*)\. Reconnect points it at this one\.$/, function (m) {
      return 'Usa el Sellbird de ' + m[1] + '. Reconectar lo apunta a este.';
    }],
    [/^(Connected|Removed)\. (.+)$/, function (m) { return T(m[1] + '.') + ' ' + T(m[2]); }],

    // ── 0.5 · Ficha de la persona ──
    [/^recorded by (.*)$/, function (m) { return 'registrado por ' + quien(m[1]); }],
    [/^Recorded (.*)$/, function (m) { return 'Registrada ' + rel(m[1]); }],
    [/^(.*)\. See Set up, Opt-outs and bounces\.$/, function (m) { return T(m[1]) + '. Mira Configuración, Bajas y rebotes.'; }],

    // ── 0.5 · Eventos y webhooks ──
    [/^Not sending: (.*)\.$/, function (m) { return 'No está enviando: ' + m[1] + '.'; }],
    [/^Signed with (.*)$/, function (m) { return 'Firmado con ' + m[1]; }],
    [/^(New lead|Reply|Meeting booked|Stage change): (.*)$/, function (m) { return T(m[1]) + ': ' + m[2]; }],
    [/^(new|talking|meeting booked|proposal|won|lost) to (new|talking|meeting booked|proposal|won|lost)$/, function (m) {
      return 'de «' + etapa(m[1]) + '» a «' + etapa(m[2]) + '»';
    }],
    [/^(Delivered|Retrying|Gave up|Not wanted|Failed) \((\d+)\)$/, function (m) { return T(m[1]) + ' (' + m[2] + ')'; }],
    [/^Set in (.*)\. The secret lives in \.env, never in that file\.$/, function (m) {
      return 'Se define en ' + m[1] + '. El secreto queda en .env, nunca en ese archivo.';
    }],
    [/^Put this in (.*) and a long random value for the secret in \.env\. Each request carries a$/, function (m) {
      return 'Pon esto en ' + m[1] + ' y un valor aleatorio largo para el secreto en .env. Cada solicitud lleva un encabezado';
    }],
    [/^Test event delivered to (\d+) endpoints?\.$/, function (m) {
      return 'Evento de prueba entregado a ' + pl(m[1], 'destino', 'destinos') + '.';
    }],

    // ── 0.5 · Textos armados en el servidor ──
    [/^(\d+) new leads have no answer yet$/, function (m) { return m[1] + ' leads nuevos todavía no tienen respuesta'; }],
    [/^(\d+) social posts drafted$/, function (m) { return m[1] + ' publicaciones para redes redactadas'; }],
    [/^(\d+) new mentions$/, function (m) { return m[1] + ' menciones nuevas'; }],
    [/^Add one TXT record on (\S+) that names your mail provider\. Google Workspace: (.*)\. Microsoft 365: (.*)\.$/, function (m) {
      return 'Agrega un registro TXT en ' + m[1] + ' que nombre a tu proveedor de correo. Google Workspace: ' + m[2] +
        '. Microsoft 365: ' + m[3] + '.';
    }],
    [/^Add a TXT record at (\S+) with: (.*)$/, function (m) { return 'Agrega un registro TXT en ' + m[1] + ' con: ' + m[2]; }],
    [/^Keep one TXT record at (\S+) and delete the others\.$/, function (m) {
      return 'Deja un solo registro TXT en ' + m[1] + ' y borra los demás.';
    }]
  ];

  // Reglas permitidas también dentro de una zona de datos.
  var SAFE_RULES = [
    [/^… and (\d+) more$/, function (m) { return '… y ' + m[1] + ' más'; }]
  ];

  var memo = {}, memoSize = 0;

  // Traduce un texto ya normalizado. Devuelve null si no hay traducción.
  function traducir(key, depth) {
    if (typeof key !== 'string' || !key) return null;
    depth = depth || 0;
    if (depth === 0) {
      key = norm(key);
      if (has(memo, key)) return memo[key];
    }
    var out = traducirSinMemo(key, depth);
    if (depth === 0) {
      if (memoSize > 4000) { memo = {}; memoSize = 0; }
      memo[key] = out; memoSize++;
    }
    return out;
  }

  function traducirSinMemo(key, depth) {
    if (has(D, key)) return D[key];
    if (depth > 4 || !/[A-Za-z]/.test(key)) return null;
    var i, m, r;
    for (i = 0; i < RULES.length; i++) {
      m = RULES[i][0].exec(key);
      if (m) {
        r = RULES[i][1](m);
        if (r !== null && r !== undefined) return r;
      }
    }
    // "· texto", "texto ·", "— texto": se conserva el signo y se traduce el resto.
    m = /^([·—]) (.+)$/.exec(key);
    if (m) { r = traducir(m[2], depth + 1); return r === null ? null : m[1] + ' ' + r; }
    m = /^(.+) ·$/.exec(key);
    if (m) { r = traducir(m[1], depth + 1); return r === null ? null : r + ' ·'; }
    // "a · b · c": cada parte por separado (basta con que una cambie).
    if (key.indexOf(' · ') !== -1) {
      var parts = key.split(' · '), changed = false;
      parts = parts.map(function (p) {
        var t = traducir(p, depth + 1);
        if (t === null) return p;
        changed = true;
        return t;
      });
      return changed ? parts.join(' · ') : null;
    }
    // "Etiqueta: 12" (títulos de las barras).
    m = /^([^:]{2,40}): (\d[\d.,]*%?)$/.exec(key);
    if (m) { r = traducir(m[1], depth + 1); return r === null ? null : r + ': ' + m[2]; }
    // "Etiqueta:" seguida de un valor en otro nodo.
    m = /^([^:]{2,60}):$/.exec(key);
    if (m) { r = traducir(m[1], depth + 1); return r === null ? null : r + ':'; }
    // "a, b, c": solo si TODAS las partes son interfaz conocida.
    if (key.indexOf(', ') !== -1) {
      var items = key.split(', '), done = [];
      for (i = 0; i < items.length; i++) {
        r = traducir(items[i], depth + 1);
        if (r === null) return null;
        done.push(r);
      }
      return done.join(', ');
    }
    return null;
  }

  function traducirDato(key) {
    key = norm(key);
    if (has(SAFE, key)) return SAFE[key];
    for (var i = 0; i < SAFE_RULES.length; i++) {
      var m = SAFE_RULES[i][0].exec(key);
      if (m) return SAFE_RULES[i][1](m);
    }
    return null;
  }

  function norm(s) { return s.replace(/\s+/g, ' ').trim(); }

  // Para el script de cobertura: ¿este trozo fijo forma parte de una regla o
  // de una entrada más larga del diccionario?
  var fuentes = null;
  function enReglas(fragment) {
    if (!fuentes) {
      fuentes = RULES.map(function (r) { return r[0].source.replace(/\\(.)/g, '$1'); }).join('\n');
    }
    var parts = norm(fragment).split(' · ');
    for (var i = 0; i < parts.length; i++) {
      var f = parts[i].replace(/^[·—] /, '').replace(/ ·$/, '').replace(/[.:]$/, '');
      if (!f || fuentes.indexOf(f) !== -1) continue;
      var found = false;
      if (f.length >= 8) for (var k in D) if (k.indexOf(f) !== -1) { found = true; break; }
      if (!found) return false;
    }
    return true;
  }

  var api = {traducir: function (s) { return traducir(s, 0); }, enReglas: enReglas};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document === 'undefined' || typeof window === 'undefined') return;
  root.SellbirdES = api;

  // ───────────────────────── 4. Fechas ─────────────────────────
  // app.js solo usa estas cadenas para mostrarlas (nunca las vuelve a
  // analizar ni las compara con un texto fijo), así que cambiar el idioma es
  // seguro. También cubre las llamadas sin idioma (el del navegador).
  ['toLocaleString', 'toLocaleDateString', 'toLocaleTimeString'].forEach(function (name) {
    var original = Date.prototype[name];
    if (typeof original !== 'function' || original.__es) return;
    var wrapped = function (locales, options) {
      if (locales === undefined || locales === 'en-US') {
        try { return original.call(this, 'es-CO', options); } catch (e) { /* idioma no disponible */ }
      }
      return original.call(this, locales, options);
    };
    wrapped.__es = true;
    Date.prototype[name] = wrapped;
  });

  // ───────────────────────── 5. Diálogos nativos ─────────────────────────
  ['alert', 'confirm', 'prompt'].forEach(function (name) {
    var original = window[name];
    if (typeof original !== 'function') return;
    window[name] = function (message) {
      var args = Array.prototype.slice.call(arguments);
      if (typeof message === 'string') args[0] = T(message);
      return original.apply(window, args);
    };
  });

  // ───────────────────────── 3. DOM ─────────────────────────

  var ATTRS = ['placeholder', 'title', 'aria-label', 'alt'];
  var ATTR_SELECTOR = '[placeholder],[title],[aria-label],[alt]';

  // Contenedores donde app.js pinta DATOS (no interfaz). Dentro de ellos solo
  // se traduce lo que está en SAFE, salvo las "islas" de interfaz de ISLAS.
  var ZONAS_DE_DATOS = [
    'script', 'style', 'textarea', 'code', 'kbd', 'pre',
    '[contenteditable=""]', '[contenteditable="true"]', '[contenteditable="plaintext-only"]',
    '[data-es-no]',
    '#log-viewer',                                   // registro del proceso
    '.query-list',                                   // consultas de búsqueda
    '#active-provider',                              // valor de configuración
    '.sig-code',                                     // código de la señal
    '#cohort-result td',                             // empresas de la cohorte
    '#contact-rows td:nth-child(2)',                 // empresa del contacto
    '#companies-list tr.clickable td:nth-child(5)',  // ubicación de la empresa
    '.cell-main', '.cell-sub',                       // nombres, cargos, dominios
    '#companies-list td .tag',                       // sector de la empresa
    '.desk-item .to', '.desk-item .sub',             // destinatario y asunto
    '.desk-pane .subject', '.desk-pane .body', '.desk-footer',   // borrador
    '.desk-pane .to-line b',                         // correo del destinatario
    '#outbox-list td',                               // destinatarios, asuntos, motivos
    '.email-step .subject', '.email-step .body', '.rcpt-who',    // campañas
    '.campaign-title h3',
    '.convo-head h3',                                // nombre de la persona
    '#companies-list .card:not(.flush) .card-head h3',   // nombre de la empresa (detalle)
    '#companies-list .card.flush .card-head .meta',      // sector · ubicación (detalle)
    '.te-head > span:not(.te-when)', '.te-body', '.td-body',   // hilos (.thread-msg: ver MIXTAS)
    '.offer-proposed-text', '.offer-idea-text', '.offer-mail',   // ofertas redactadas
    '.inbox-row .addr', '.inbox-avatar', '.avatar',
    '.tl-agent',                                     // nombre del agente
    '.run .name',                                    // etapa de la ejecución
    // 0.5
    '.tb', '.lead-fields', '.notes',                 // lo que escribió la persona, borradores, notas
    '.draft-mail .subject', '.draft-mail .body',     // borrador de correo
    '.draft-head .grow',                             // destinatario y asunto del borrador
    '.lead-row .grow > .t',                          // nombre del lead, título de la mención
    '.person-head h1',                               // nombre de la persona
    '.mono'                                          // método y ruta de una llamada del agente
  ].join(',');
  var ISLAS = [
    '[data-es-si]',
    '#help pre',                                     // los tres pasos de "Primeros pasos"
    '.desk-item .to .tag', '.rcpt-who .mini', '.cell-sub .mini',
    '#outbox-list td .badge', '.desk-context .v .muted',
    '.company-card-head .hint code',
    '.lead-row .grow > .t .tag'                      // 0.5: estado del lead, la mención o la publicación
  ].join(',');

  // Zonas mixtas: dato + una parte fija de interfaz. Cada una dice qué se
  // puede traducir ahí dentro (y nada más).
  var TIEMPO = [/^in \d+[mh]$/, /^\d+[mh] ago$/, /^just now$/, /^Yesterday$/];
  function soloTiempo(key) {
    var changed = false;
    var parts = key.split(' · ').map(function (p) {
      var ok = p === 'They' || p === 'Them' || p === 'You';
      for (var i = 0; !ok && i < TIEMPO.length; i++) ok = TIEMPO[i].test(p);
      if (!ok) return p;
      changed = true;
      return T(p);
    });
    return changed ? parts.join(' · ') : null;
  }
  // Filas de "en qué se basa el borrador": estas llevan dato; las demás
  // (Encontrado por, Correo, Señales) llevan etiquetas de interfaz.
  var FILAS_DATO = {"Company": 1, "Empresa": 1, "Website": 1, "Sitio web": 1, "About": 1, "Descripción": 1,
    "Contact": 1, "Contacto": 1, "Campaign": 1, "Campaña": 1, "Writer notes": 1, "Notas de Writer": 1};
  var FILAS_DATO_EMPRESA = {"Website": 1, "Sitio web": 1, "Sector": 1, "Area": 1, "Zona": 1,
    "People named on site": 1, "Personas nombradas en el sitio": 1, "Contact form": 1, "Formulario de contacto": 1,
    "Hiring": 1, "Contratando": 1, "Tech on website": 1, "Tecnología del sitio": 1,
    "First found": 1, "Encontrada por primera vez": 1};
  function filaEsDato(celda, filas) {
    var k = celda && celda.previousElementSibling;
    return !!(k && has(filas, norm(k.textContent)));
  }
  var MIXTAS = [
    ['.convo-head .sub', soloTiempo],                // empresa · correo · hace 3 min
    ['.thread-msg', function (key, el) {             // remitente · hace 3 min; el resto es el mensaje
      return el.closest('.sender') ? soloTiempo(key) : null;
    }],
    ['.desk-context .v', function (key, el) {
      return filaEsDato(el.closest('.desk-context .v'), FILAS_DATO) ? null : traducir(key, 0);
    }],
    ['#companies-list .card:not(.flush) td:nth-child(2)', function (key, el) {   // ficha de la empresa
      return filaEsDato(el.closest('td'), FILAS_DATO_EMPRESA) ? null : traducir(key, 0);
    }],
    ['.company-card-head .hint', function (key, el) {
      // "Empresa · correo" es dato; las demás pistas son interfaz.
      return el.closest('.company-card').getAttribute('aria-labelledby') === 'co-sender-h' ? null : traducir(key, 0);
    }]
  ];
  function porZonaMixta(el, key) {
    for (var i = 0; i < MIXTAS.length; i++) {
      if (el.closest(MIXTAS[i][0])) return {out: MIXTAS[i][1](key, el)};
    }
    return null;
  }

  var hechoTexto = new WeakMap();      // nodo de texto → último valor visto o escrito
  var hechoAttr = new WeakMap();       // elemento → {atributo: último valor}
  var zonaCache = null;                // por lote

  // 'isla' (interfaz dentro de una zona de datos), 'dato' o '' (interfaz normal).
  function zona(el) {
    for (var e = el; e && e.nodeType === 1 && e !== document.body; e = e.parentElement) {
      if (zonaCache && zonaCache.has(e)) return zonaCache.get(e);
      var r = e.matches(ISLAS) ? 'isla' : e.matches(ZONAS_DE_DATOS) ? 'dato' : null;
      if (r !== null) { if (zonaCache) zonaCache.set(el, r); return r; }
    }
    if (zonaCache) zonaCache.set(el, '');
    return '';
  }

  function porContexto(el, key) {
    if (!has(CTX_KEYS, key)) return null;
    for (var i = 0; i < CTX.length; i++) {
      if (has(CTX[i][1], key) && el.closest(CTX[i][0])) return CTX[i][1][key];
    }
    return null;
  }

  function traducirTexto(node) {
    var raw = node.nodeValue;
    if (!raw || hechoTexto.get(node) === raw) return;
    hechoTexto.set(node, raw);
    if (!/[A-Za-z]/.test(raw)) return;
    var el = node.parentNode;
    if (!el || el.nodeType !== 1) return;
    var key = norm(raw);
    if (!key) return;
    var out, mixta, z = zona(el);
    if (z === 'dato') out = traducirDato(key);
    else if (z !== 'isla' && (mixta = porZonaMixta(el, key))) out = mixta.out;
    else out = porContexto(el, key) || traducir(key, 0);
    if (out === null || out === key) return;
    var value = /^\s*/.exec(raw)[0] + out + /\s*$/.exec(raw)[0];
    hechoTexto.set(node, value);
    node.nodeValue = value;
  }

  function traducirAtributos(el, only) {
    var tag = el.tagName;
    if (tag === 'SCRIPT' || tag === 'STYLE') return;
    var seen = hechoAttr.get(el);
    for (var i = 0; i < ATTRS.length; i++) {
      var a = ATTRS[i];
      if (only && only !== a) continue;
      var v = el.getAttribute(a);
      if (!v || (seen && seen[a] === v)) continue;
      if (!seen) { seen = {}; hechoAttr.set(el, seen); }
      seen[a] = v;
      if (!/[A-Za-z]/.test(v)) continue;
      var out = traducir(v, 0);
      if (out === null || out === v) continue;
      seen[a] = out;
      el.setAttribute(a, out);
    }
  }

  function recorrer(rootNode) {
    if (rootNode.nodeType === 3) { traducirTexto(rootNode); return; }
    if (rootNode.nodeType !== 1) return;
    var tag = rootNode.tagName;
    if (tag === 'SCRIPT' || tag === 'STYLE') return;
    var walker = document.createTreeWalker(rootNode, NodeFilter.SHOW_TEXT, null);
    var nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    for (var i = 0; i < nodes.length; i++) traducirTexto(nodes[i]);
    if (rootNode.matches(ATTR_SELECTOR)) traducirAtributos(rootNode);
    var withAttrs = rootNode.querySelectorAll(ATTR_SELECTOR);
    for (i = 0; i < withAttrs.length; i++) traducirAtributos(withAttrs[i]);
  }

  var observer = null;

  function procesar(records) {
    zonaCache = new Map();
    try {
      for (var i = 0; i < records.length; i++) {
        var rec = records[i];
        if (rec.type === 'childList') {
          for (var j = 0; j < rec.addedNodes.length; j++) {
            var node = rec.addedNodes[j];
            if (node.isConnected) recorrer(node);
          }
        } else if (rec.type === 'characterData') {
          if (rec.target.isConnected) traducirTexto(rec.target);
        } else if (rec.type === 'attributes') {
          traducirAtributos(rec.target, rec.attributeName);
        }
      }
    } catch (e) {
      // Una falla de traducción nunca debe tumbar el panel.
      if (root.console && console.warn) console.warn('es.js:', e);
    } finally {
      zonaCache = null;
      // Los cambios que acabamos de hacer no se vuelven a procesar.
      if (observer) observer.takeRecords();
    }
  }

  function iniciar() {
    document.documentElement.lang = 'es';
    zonaCache = new Map();
    try { recorrer(document.body); } catch (e) { if (root.console && console.warn) console.warn('es.js:', e); }
    zonaCache = null;
    observer = new MutationObserver(procesar);
    observer.observe(document.body, {
      childList: true, subtree: true, characterData: true,
      attributes: true, attributeFilter: ATTRS
    });
  }

  if (document.body) iniciar();
  else document.addEventListener('DOMContentLoaded', iniciar);
})(typeof window !== 'undefined' ? window : this);
