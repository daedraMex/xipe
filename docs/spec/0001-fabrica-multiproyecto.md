# Spec 0001 — Xipe: la fábrica multiproyecto

Grill del 15 de diciembre de 2026 (paso B). Decisiones de fondo: [ADR-0001](../adr/0001-una-vm-desechable-por-ticket.md) y [ADR-0002](../adr/0002-revision-por-rondas-y-merge-por-nivel-de-riesgo.md). Vocabulario: [GLOSSARY.md](../../GLOSSARY.md).

## Problem Statement

La Dueña tiene siete proyectos (la Tienda en commerce-platform, la landing de Iara, su CV, el sitio de Grupo Berlek, Anime Sourcing OS, Maat y la app de Iara) y una sola fábrica que solo trabaja en la Tienda. Esa fábrica corre en su ThinkCentre de 16 GB, toma un ticket por hora y cuida el aislamiento del agente con usuarios de Linux, reglas de sudoers y pasos a mano en la máquina. Si se extendiera a siete proyectos así, cada proyecto esperaría su turno y la máquina se quedaría sin RAM con dos checks pesados a la vez.

Además, hoy la Dueña hace de mensajera: recibe cada PR, se lo pasa a Claude para revisarlo, regresa las anotaciones y aprueba. Eso no escala a siete proyectos y contradice lo que ella quiere: planear con Claude, validar en staging y dar el paso a producción, nada más.

La prueba de la landing de Iara con el master de goose (14 dic) dejó claro lo que pasa sin una fábrica con reglas: el agente se calificó a sí mismo y dejó errores que nadie reportó, dijo "terminé" sin haber subido nada, pidió aprobación comando por comando y, en modo automático, podía leer la llave de su propio bot.

## Solution

Xipe es la fábrica, mudada a su propio repo y convertida en una receta que cualquier proyecto puede usar. La Dueña pone la etiqueta `ready-for-agent` en un issue de cualquiera de sus repos y GitHub arranca una Cocina para ese Ticket: una VM desechable de GitHub Actions donde el Constructor programa, corre el Check y pasa por Rondas de revisión con un Revisor de otra familia de modelo, hasta que una Ronda sale limpia. Después, otra máquina distinta, que nunca ejecuta el código nuevo, revisa las Rutas protegidas y abre el PR con el Bot del proyecto.

Los siete repos son públicos, así que las Cocinas son gratis y sin límite de minutos. Corren hasta siete en paralelo, una por repo. Según el Nivel de aprobación del proyecto, el PR se mezcla solo o espera el clic de la Dueña; lo Sensible siempre espera su clic. Lo que llega a `main` se publica solo en staging, y producción es siempre un clic de ella. Telegram avisa con `[Proyecto]` al inicio y un GitHub Project junta todo en un solo tablero.

El ThinkCentre deja de cocinar: se queda con la Oficina (la planeación con el master) y la fábrica local se retira cuando la Tienda ya cocine en Xipe.

## User Stories

### Disparo y firma
1. Como Dueña, quiero poner `ready-for-agent` en un issue de cualquiera de mis repos y que se cocine solo, para no tener que avisarle a nadie ni esperar a la siguiente hora.
2. Como Dueña, quiero que una Cocina solo arranque si la etiqueta la puse yo, para que ningún bot (ni el de la Oficina, ni el de la fábrica) pueda dar luz verde a un ticket.
3. Como Dueña, quiero que si alguien más pone `ready-for-agent`, la Cocina no haga nada y me avise por Telegram, para enterarme de intentos raros.
4. Como Dueña, quiero que un ticket de pantallas sin link de Figma no se cocine, se marque `needs-decision` y me avise, para que el agente nunca invente un diseño.
5. Como Dueña, quiero marcar con `no-ui` los tickets que no son de pantallas, para que no se les pida link de Figma.
6. Como Dueña, quiero que un ticket con `needs-decision` o con bloqueos abiertos no se cocine, para que el agente no adivine lo que yo no he decidido.
7. Como Dueña, quiero que el master de la Oficina pueda crear y proponer tickets pero nunca ponerles `ready-for-agent`, para que esa firma siga siendo solo mía.

### La Cocina
8. Como Dueña, quiero que cada Ticket se cocine en su propia VM desechable, para que los proyectos no se peleen por RAM, puertos ni archivos.
9. Como Dueña, quiero que mis siete proyectos puedan cocinar al mismo tiempo, para no esperar turnos entre proyectos.
10. Como Dueña, quiero que dentro de un mismo repo los tickets se cocinen uno por uno, para que dos agentes no se pisen el mismo archivo.
11. Como Dueña, quiero poder subir a dos las Cocinas simultáneas de un repo cambiando un número, para acelerar un proyecto si se queda atrás.
12. Como Dueña, quiero que el Constructor use DeepSeek (flash por defecto, pro para tickets `strong-model`), para mantener barato el trabajo diario.
13. Como Dueña, quiero que el Constructor no termine mientras el Check de su repo falle y lo pueda arreglar, para no recibir PRs rotos.
14. Como Dueña, quiero que el Constructor anote sus decisiones y deje una pregunta abierta en lugar de adivinar cuando algo no es seguro, para poder contestarla en el ticket.
15. Como Dueña, quiero que el Constructor siga la "escalera" (reusar lo que ya existe en el repo, la librería estándar o la plataforma antes de escribir código nuevo), para recibir cambios chicos y fáciles de revisar.
16. Como Dueña, quiero que el Constructor reciba el reglamento general de Xipe más el AGENTS.md de cada proyecto, para que cada repo explique su stack y su diseño sin repetir las reglas comunes.
17. Como Dueña, quiero que cada Cocina tenga un tope de tiempo y de pasos, para que un ticket roto no gaste horas de modelo.

### La revisión
18. Como Dueña, quiero que un Revisor de otra familia de modelo (Sonnet) revise cada cambio contra el ticket, el REVIEW.md del proyecto y el código que el cambio afecta, para no ser yo quien lo lea línea por línea.
19. Como Dueña, quiero que el Constructor corrija lo que el Revisor encuentre y que se repita hasta que una Ronda salga limpia, para recibir el PR ya pulido.
20. Como Dueña, quiero que después de tres Rondas con hallazgos sin resolver la Cocina se detenga y me avise qué quedó pendiente, para decidir yo.
21. Como Dueña, quiero ver en el PR qué encontró el Revisor en cada Ronda y cómo se resolvió, para confiar en el resultado sin repetir la revisión.
22. Como Dueña, quiero que la Cocina no arranque si el Revisor de un proyecto es de la misma familia que su Constructor, para que nunca se califique a sí mismo.
23. Como Dueña, quiero que cuando yo pida cambios en un PR ("Request changes"), una Cocina nueva los atienda sobre la misma rama, para no tener que crear otro ticket.

### La entrega
24. Como Dueña, quiero que la máquina que hace push y abre el PR sea distinta de la que corrió al agente, para que el agente nunca pueda leer la llave del Bot.
25. Como Dueña, quiero que las máquinas que corren un modelo nunca tengan el token del Bot, para que una inyección de instrucciones no pueda escribir en mis repos.
26. Como Dueña, quiero que un cambio que toque una Ruta protegida no se entregue y se me avise, para que el agente no pueda debilitar sus propios controles.
27. Como Dueña, quiero que las Rutas protegidas tengan una base fija para todos los proyectos y que cada proyecto solo pueda sumar más, para que nadie pueda abrir `check.sh` o `.github/` desde la configuración de un repo.
28. Como Dueña, quiero que el PR salga a nombre del Bot de su proyecto y con `Closes #<ticket>`, para saber de dónde viene y que el ticket se cierre solo.
29. Como Dueña, quiero que la rama de cada ticket sea `nf/<número>-<slug>` y que nunca se haga push a `main` ni force-push, para que el historial sea predecible.

### Aprobación y staging
30. Como Dueña, quiero que en el CV, Berlek y la landing de Iara el PR se mezcle solo cuando la revisión salga limpia y los checks pasen, para solo probar en staging.
31. Como Dueña, quiero que en la Tienda y en Maat el PR espere mi clic, para decidir yo en lo que toca dinero, clientes o archivos de abogados.
32. Como Dueña, quiero que lo Sensible (migraciones, pagos, cuentas, dependencias nuevas, rutas que el proyecto marque y riesgos que señale el Revisor) siempre espere mi clic, aunque el proyecto sea automático.
33. Como Dueña, quiero que lo que llega a `main` se publique solo en staging y que Telegram me mande el link, para probarlo desde el celular.
34. Como Dueña, quiero que producción solo se publique con mi clic, para que esa siga siendo mi firma final.
35. Como Dueña, quiero que la Cocina nunca reciba llaves de producción ni de la plataforma de despliegue, para que un agente no pueda publicar nada al público.

### Avisos y tablero
36. Como Dueña, quiero que cada aviso de Telegram empiece con `[Proyecto]`, para saber de qué repo es sin abrirlo.
37. Como Dueña, quiero un aviso cuando un PR quede listo, cuando algo esté listo en staging, cuando una Cocina se atore y cuando se ignore un ticket, para no tener que revisar GitHub a cada rato.
38. Como Dueña, quiero un GitHub Project que junte los issues y PRs de los siete repos, para ver en un solo lugar qué está listo, qué se cocina y qué espera mi revisión.
39. Como Dueña, quiero que el resumen semanal traiga una línea por proyecto (tickets entregados, atorados y tiempo de revisión), para ajustar dónde poner atención.

### Configuración de proyectos
40. Como Dueña, quiero que cada proyecto declare en un archivo protegido de su repo su nombre, Nivel de aprobación, Áreas y Checks, modelos, Rutas protegidas extra y si exige Figma, para que la Cocina se adapte a cada repo sin cambiar el código de Xipe.
41. Como Dueña, quiero que un proyecto sin Áreas declaradas use `scripts/check.sh` para todo el repo, para que los proyectos chicos no tengan que configurar nada.
42. Como Dueña, quiero que la Tienda conserve sus dos Áreas (backend y consola), para no correr Playwright cuando un ticket solo toca el backend.
43. Como Dueña, quiero que cada repo llame a la Cocina con un archivo cortito que apunta a una versión fija de Xipe, para que una mejora en Xipe no entre a mis proyectos sin que yo suba la versión.
44. Como Dueña, quiero conectar un proyecto nuevo con un solo comando (etiquetas, ambientes, secretos, protección de `main`), para no repetir quince pasos a mano en cada repo.
45. Como Dueña, quiero que cada proyecto tenga su propio Bot instalado solo en su repo, para que una llave robada no sirva en los demás.
46. Como Dueña, quiero que los secretos de modelo y del Bot vivan en ambientes separados de cada repo, para que cada máquina de la Cocina solo vea lo suyo.
47. Como Dueña, quiero que la Cocina corra el Check con valores de mentira en lugar del `.env` real, para que nunca haga falta un secreto de producción para construir.

### Xipe se cuida a sí mismo
48. Como Dueña, quiero que Xipe nunca cocine tickets de su propio repo, para que un agente no pueda relajar las reglas que lo vigilan.
49. Como Dueña, quiero que los cambios a Xipe los escriba Claude en el chat y yo los apruebe, para que las reglas de la fábrica siempre pasen por mí.
50. Como Dueña, quiero que Xipe conserve la historia y las pruebas de la fábrica actual, para no perder lo que ya se aprendió y se arregló.

### La mudanza
51. Como Dueña, quiero estrenar la Cocina con la landing de Iara, que ya existe y solo tendrá cambios chicos, para que un error de la Cocina no se confunda con un ticket grande.
52. Como Dueña, quiero que después entren el CV, Berlek, Anime Sourcing OS, Maat y la app de Iara, en ese orden, cada uno con su paso A.
53. Como Dueña, quiero que la Tienda siga con su fábrica local hasta que su Cocina haya entregado bien sus primeros PRs, para que nunca se quede sin fábrica.
54. Como Dueña, quiero retirar la fábrica local del ThinkCentre con un solo script, para recuperar la máquina para la Oficina sin pasos sueltos.
55. Como Dueña, quiero que `quetzal-daedra-bot` reciba una llave nueva antes de ser el Bot de la landing de Iara, porque la anterior estuvo al alcance de un agente.

## Implementation Decisions

### Forma general
- Xipe es un repo público que contiene dos cosas: el paquete de Python de la fábrica (heredado de `tools/factory`, con su historia) y un **workflow reutilizable** de GitHub Actions (la receta de la Cocina). Cada proyecto tiene un workflow cortito que llama a la receta en una versión fija (tag o SHA) de Xipe.
- No hay servidor central. El despachador es GitHub: el evento `issues: labeled` con `ready-for-agent` arranca la Cocina de ese repo, y `pull_request_review` con "changes requested" de la Dueña arranca una Cocina de corrección sobre la rama del PR.
- La firma se verifica con el remitente del evento: la Cocina sigue solo si quien puso la etiqueta (o pidió los cambios) es `daedraMex`. Si no, no cocina, comenta en el issue que se ignoró y avisa por Telegram.
- Se conserva la espera por contratos de la Tienda (ADR-0031 de commerce-platform): un ticket que define o cambia un contrato que ya tiene un PR abierto no se cocina, y se avisa por Telegram.
- El límite por repo es un grupo de `concurrency` en el workflow que llama (uno por defecto). El tope global es el que da GitHub en el plan Free (20 trabajos), y el freno real es la Dueña: solo se cocina lo que ella etiqueta.

### Las tres máquinas de una Cocina
- **Cocinar** (con modelos, sin Bot): hace checkout del commit de `main` (o de la rama del PR en una corrección), instala lo que pide el proyecto, arma el prompt (reglamento de Xipe + AGENTS.md + ticket como dato no confiable) y corre el ciclo Constructor → Check → Revisor por Rondas, hasta una Ronda limpia o hasta 3 Rondas. Tiene las llaves de DeepSeek y Anthropic y un `GITHUB_TOKEN` de solo lectura. Su salida es un artefacto: el parche, la bitácora de decisiones, los hallazgos de cada Ronda y los logs de los Checks.
- **Verificar** (sin secretos): aplica el parche sobre un checkout limpio, revisa las Rutas protegidas con el código de Xipe (no con el del repo) y vuelve a correr los Checks de las Áreas tocadas desde cero, sin nada que el agente haya dejado en su máquina.
- **Entregar** (con el Bot, sin modelos y sin ejecutar el código nuevo): crea un token de la App del proyecto en ese momento, hace commit como `<bot>[bot]`, push a `nf/<n>-<slug>`, abre el PR con `Closes #<n>`, publica los hallazgos de cada Ronda como comentarios, aplica las etiquetas de riesgo, decide el merge según el Nivel de aprobación y avisa por Telegram.
- Regla que el código hace cumplir: ninguna máquina que corre un modelo recibe la llave ni el token del Bot, y la máquina que tiene el Bot no ejecuta código del repo.

### Configuración por proyecto
- Cada repo tiene un archivo de configuración de Xipe en su raíz, que es Ruta protegida. Declara: nombre visible del proyecto (para Telegram), Nivel de aprobación (`automatico` o `duena`), Áreas (carpetas → script de Check; por defecto todo el repo → `scripts/check.sh`), modelos de los tres papeles (con valores por defecto en Xipe), Rutas protegidas extra, Rutas sensibles extra y si exige Figma.
- Valores por defecto de los papeles: Constructor `deepseek/deepseek-flash`, Constructor fuerte `deepseek/deepseek-v4-pro`, Revisor Claude Sonnet. La Cocina se niega a arrancar si el Revisor es de la misma familia que alguno de los Constructores.
- Las Rutas protegidas base viven en el código de Xipe y aplican a todos: `.github/`, `.opencode/`, `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`, `docs/adr/`, el archivo de configuración de Xipe, todos los scripts de Check declarados, la configuración de lint, de pruebas y de Lighthouse, y los manifiestos y lockfiles (`package.json`, `package-lock.json`, `pnpm-lock.yaml`, `pyproject.toml`, `uv.lock` y los de Gradle), salvo con la etiqueta de dependencias. La configuración del proyecto solo puede sumar.
- Lo Sensible (siempre espera el clic de la Dueña): migraciones, cambios de dependencias, Rutas sensibles del proyecto y cualquier hallazgo que el Revisor marque como riesgo.

### Bots y secretos
- Un Bot (GitHub App) por proyecto, con permisos de contenido, pull requests e issues, instalado solo en su repo. `quetzal-daedra-bot` pasa a ser el Bot de la landing de Iara, con llave nueva y permiso de issues; su llave vieja se borra de GitHub y de la caja de goose. `xolo-bot` sigue siendo el Bot de la Tienda.
- El master de la Oficina recibe un Bot propio con permiso de issues y lectura de código en los repos de proyectos, y nada más.
- En cada repo, dos ambientes de GitHub: uno para la máquina Cocinar (llaves de modelos) y otro para la máquina Entregar (App ID y llave del Bot, token de Telegram). La máquina Verificar no usa ninguno.
- Las llaves de modelos son exclusivas de la fábrica y tienen tope de gasto en la cuenta de cada proveedor. Ninguna llave de producción, de pagos ni de la plataforma de despliegue entra a un repo de proyecto como secreto de Xipe.

### Aprobación, merge y staging
- Nivel `automatico` (CV, Berlek, landing de Iara): si la Ronda final salió limpia, los Checks pasan y no hay nada Sensible, la máquina Entregar activa el auto-merge; si hay algo Sensible, etiqueta el PR para la Dueña y no lo activa. En estos repos, `main` exige PR y los checks, pero no una aprobación; ni el Bot ni nadie más puede hacer push directo a `main`.
- Nivel `duena` (Tienda, Maat): `main` exige aprobación de la Dueña como CODEOWNER; la máquina Entregar marca el PR como listo y activa el auto-merge, que solo procede con su aprobación.
- `main` se publica solo en staging, con la herramienta de cada proyecto (Dokploy, Cloudflare u otra), sin llaves en la Cocina; producción es un clic de la Dueña. Cómo se arma el staging de cada proyecto se decide en su paso A.

### Lo que se reutiliza de la fábrica actual
- Pasa a la máquina Cocinar: el ciclo de intentos, el armado del prompt, la selección de Áreas y los Checks por Área, la selección de modelo y el paso del Revisor.
- Pasa a la máquina Verificar: la revisión de Rutas protegidas y de contratos del diff.
- Pasa a la máquina Entregar: la publicación (commit, push, PR, etiquetas, auto-merge), el cuerpo del PR y la notificación.
- Se retira, porque la VM desechable hace ese trabajo: el aislamiento entre usuarios de Linux, las reglas de sudoers, los hogares por corrida, el bloqueo de cron del agente, la sonda de limpieza, la limpieza de worktrees, el candado de corrida, la libreta de intentos y la auto-actualización.
- Se adapta: el reglamento del Constructor pierde todo lo específico de la Tienda y recibe Checks y Rutas protegidas desde la configuración; la escalera de ponytail entra al reglamento como una copia fija con su licencia MIT citada; el revisor suma la lista de ponytail-review (leer el código que el cambio afecta, no solo el diff).

### Resumen semanal
- Un workflow programado en Xipe arma el resumen semanal con la API pública de GitHub (los siete repos son públicos) y lo manda por Telegram, con una línea por proyecto.

### Herramienta de conexión
- Un comando de Xipe que la Dueña corre en su máquina con `gh` para conectar un repo: crea las etiquetas, los dos ambientes y sus secretos (pidiéndolos sin mostrarlos), el workflow que llama a la Cocina, el archivo de configuración y las reglas de `main` según el Nivel. Es idempotente y al final verifica que todo quedó.

### La mudanza
1. Xipe recibe la historia de `tools/factory` con `git subtree split`; esta spec y sus ADRs entran encima.
2. Se construye la receta de la Cocina y la herramienta de conexión.
3. Estreno con la landing de Iara (paso A: AGENTS.md reescrito para la Cocina, `scripts/check.sh` con la lista de "antes de decir listo", CI, `main` protegido con checks, etiquetas, Bot con llave nueva, staging automático).
4. Entran el CV, Berlek, Anime Sourcing OS, Maat y la app de Iara, cada uno con su paso A.
5. La Tienda pasa a la Cocina al final; su fábrica local sigue hasta que la Cocina entregue bien sus primeros PRs.
6. Un script retira la fábrica local del ThinkCentre (timer, usuario del agente, sudoers, carpetas y llaves que ya no se usan). En commerce-platform se borra `tools/factory` con una nota que apunta a Xipe y ADR-0025 se marca como reemplazado por ADR-0001 de Xipe.

## Testing Decisions

- Una buena prueba revisa el comportamiento que se ve desde fuera (qué ticket se cocina o se ignora, qué entrega o qué bloquea cada máquina, qué aviso sale), no cómo está escrito por dentro.
- Costura principal: los comandos de las tres máquinas del paquete de Xipe (`cocinar`, `verificar`, `entregar`) corridos con repos de prueba en disco y dobles de `gh`, OpenCode y Telegram. Es la misma técnica que ya usan las pruebas de `tools/factory` (respuestas grabadas de `gh` en fixtures y ejecutores falsos), que son el antecedente directo.
- Casos que deben quedar cubiertos: etiqueta puesta por alguien que no es la Dueña; ticket sin Figma; ticket con `needs-decision`; Revisor de la misma familia; diff que toca una Ruta protegida base y otra extra; configuración de proyecto que intenta quitar una protección base; Ronda limpia contra tres Rondas con pendientes; Nivel `automatico` con y sin algo Sensible; Nivel `duena`; corrección por "Request changes"; Área no declarada (usa `scripts/check.sh`).
- Una prueba de punta a punta en un repo público de práctica, con un ticket trivial, antes de conectar la landing de Iara: comprueba el disparo, las tres máquinas, el PR del Bot, el auto-merge y el aviso.
- La regla "ninguna máquina con modelo tiene el Bot" se prueba leyendo el workflow reutilizable: una prueba falla si un trabajo que corre un modelo declara el ambiente del Bot o si el trabajo que entrega ejecuta scripts del repo.

## Out of Scope

- La planeación en la Oficina (master de goose, su Bot de solo issues, iris) más allá de lo que toca a la firma.
- El staging y el despliegue de cada proyecto: aquí solo se fija la regla; cada uno se arma en su paso A.
- El paso A de cada repo (AGENTS.md, REVIEW.md, `scripts/check.sh`, CI) salvo como requisito para conectarlo.
- Cocinas en paralelo dentro de un mismo repo más allá de subir el número de `concurrency`.
- Runners propios o más grandes: solo se usan los runners estándar gratuitos de repos públicos.
- Usar Copilot coding agent, Codex o Claude Code en la nube en lugar de Xipe.
- OpenSpec: los planos se siguen haciendo con grill, to-spec y to-tickets.

## Further Notes

- Los repos públicos tienen logs de Actions públicos: el reglamento prohíbe imprimir datos sensibles y Maat nunca lleva documentos de clientes en el repo ni en los logs.
- La compilación de iOS de la app de Iara puede usar los runners de macOS gratuitos de repos públicos; Gradle se mide cuando le toque.
- El CV ya está en `daedraMex/cv-erika-flores` (Astro 7 con islas de React, npm); compila limpio sin `.env` en unos segundos. Su presupuesto de JavaScript es propio: no se copia el de la landing de Iara.
- Investigación que sostiene el diseño (15 dic): Copilot coding agent, Codex cloud, Claude Code en la nube, Cursor y Jules corren cada tarea en su propia VM; goose limita sus subagentes a 10 en la misma máquina; `dsh-superagent` de DeepSeek separa coordinador y trabajadores pero no aísla a nivel de sistema operativo. Los runners estándar de GitHub para repos públicos son gratis y sin límite (4 CPU, 16 GB).
