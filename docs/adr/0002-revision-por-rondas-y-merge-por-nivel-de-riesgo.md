---
status: accepted
---

# La revisión es automática por Rondas y el merge depende del Nivel de aprobación del proyecto

Un Revisor de otra familia de modelo revisa cada cambio dentro de la Cocina y el Constructor lo corrige, Ronda tras Ronda, hasta que una sale limpia (máximo tres; si no, se avisa a la Dueña). Después, el merge depende del Nivel de aprobación del proyecto: en `automatico` (CV, Berlek, landing de Iara) el PR se mezcla solo y la Dueña prueba en staging; en `duena` (Tienda, Maat) espera su clic. Lo Sensible (migraciones, dependencias, Rutas sensibles y riesgos que marque el Revisor) siempre espera su clic. Se decidió así porque la Dueña no quiere hacer de mensajera entre el agente y Claude en cada PR, y su firma de fondo ya existe en dos lugares: la etiqueta `ready-for-agent` y el clic que publica en producción.

## Considered Options

- **Su aprobación en cada PR de todos los proyectos**: la deja revisando y pasando links "eternamente"; no escala a siete proyectos.
- **Que Claude apruebe los PRs desde el navegador de la Dueña**: GitHub lo vería como su aprobación y la protección de `main` se volvería decorativa (un agente escribe, otro revisa y un tercero aprueba en su nombre).

## Consequences

- En los repos `automatico`, `main` exige PR y los checks, pero no una aprobación; la máquina Entregar decide si activa el auto-merge con el código de Xipe, no con el del repo.
- `main` se publica solo en staging; producción nunca se publica sin la Dueña.
