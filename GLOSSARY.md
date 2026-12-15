# Xipe

La fábrica de agentes de la Dueña: convierte tickets firmados en PRs revisados para todos sus proyectos.

## Personas y papeles

**Dueña**:
La persona que firma los tickets, aprueba lo que su Nivel exige y publica en producción. En GitHub es `daedraMex`.
_Avoid_: Owner, usuaria, admin

**Constructor**:
El modelo que programa un Ticket dentro de la Cocina. Hay uno por defecto y uno fuerte para tickets `strong-model`.
_Avoid_: Builder, agente (a secas), worker

**Revisor**:
El modelo, siempre de otra familia que el Constructor, que revisa cada cambio antes de entregarlo.
_Avoid_: Reviewer, QA, validador

**Bot**:
La GitHub App de un proyecto, instalada solo en su repo, con la que se hace push y se abre el PR.
_Avoid_: Token, cuenta-robot

**Oficina**:
El lugar donde la Dueña planea con el master (acp-agent-ui en el ThinkCentre); hace tickets, no código.
_Avoid_: Fábrica (para la planeación)

## Trabajo

**Ticket**:
Un issue de un repo de proyecto que la Dueña firmó con `ready-for-agent`.
_Avoid_: Tarea, pedido, job

**Firma**:
La etiqueta `ready-for-agent` puesta por la Dueña; puesta por cualquier otro no cuenta.
_Avoid_: Aprobación (eso es en el PR)

**Cocina**:
Una corrida de Xipe para un Ticket: tres máquinas desechables (Cocinar, Verificar y Entregar) que terminan en un PR o en un aviso.
_Avoid_: Run, turno, job, sandbox

**Ronda**:
Un ciclo dentro de la Cocina: el Revisor revisa el cambio y el Constructor corrige lo que encontró.
_Avoid_: Iteración, intento

**Check**:
El script de un Área que prueba que el cambio está bien; si falla, el Constructor sigue trabajando.
_Avoid_: CI (es el mismo script, pero CI es donde corre en los PRs)

**Área**:
Una parte de un repo con su propio Check; por defecto, todo el repo con `scripts/check.sh`.
_Avoid_: Módulo, paquete

## Reglas

**Ruta protegida**:
Un archivo o carpeta que el Constructor no puede cambiar; si lo toca, el cambio no se entrega.
_Avoid_: Archivo bloqueado, ruta prohibida

**Sensible**:
Un cambio que siempre espera el clic de la Dueña, aunque el proyecto sea automático: migraciones, dependencias, Rutas sensibles del proyecto o un riesgo que marque el Revisor.
_Avoid_: Crítico, peligroso

**Nivel de aprobación**:
Lo que un proyecto exige para mezclar un PR limpio: `automatico` (se mezcla solo) o `duena` (espera su clic).
_Avoid_: Modo, política
