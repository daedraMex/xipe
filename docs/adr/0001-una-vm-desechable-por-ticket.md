---
status: accepted
---

# Cada Ticket se cocina en su propia VM desechable de GitHub Actions, disparada por la etiqueta de la Dueña

La fábrica pasa de correr un ticket por hora en el ThinkCentre de la Dueña a correr cada Ticket en su propia VM desechable de GitHub Actions, arrancada por el evento de GitHub cuando la Dueña pone `ready-for-agent` en un issue. No hay servidor central: GitHub despacha, una Cocina por repo a la vez, hasta siete proyectos en paralelo. Es el mismo patrón de Copilot coding agent, Codex cloud, Claude Code en la nube, Cursor y Jules, pero con los modelos baratos de la Dueña (DeepSeek), sus reglas (firma, Rutas protegidas, Check, Revisor de otra familia) y gratis, porque todos sus repos son públicos y ahí los runners estándar no tienen costo ni límite de minutos. Reemplaza a ADR-0025 de commerce-platform.

## Considered Options

- **Un turno a la vez en el ThinkCentre, en rueda entre proyectos**: se diseñó completo y se descartó porque siete proyectos esperarían turno y 16 GB no alcanzan para dos Checks pesados al mismo tiempo.
- **Contenedores por ticket en el ThinkCentre** (como OpenHands): da paralelo, pero con 16 GB caben dos o tres a la vez y sigue haciendo falta administrar la máquina.
- **Usar el producto tal cual** (Copilot coding agent u otro): no hay que construir nada, pero cuesta suscripción, usa los modelos del proveedor y no permite imponer las reglas de la Dueña.

## Consequences

- Una Cocina son tres máquinas: Cocinar (modelos, sin Bot), Verificar (sin secretos) y Entregar (Bot, sin modelos y sin ejecutar el código nuevo). Ninguna máquina con modelo recibe el token del Bot: es la lección de la prueba de la landing de Iara, donde el agente podía leer la llave de su propio bot.
- La firma se verifica con el remitente del evento: solo cuenta si la etiqueta la puso `daedraMex`.
- Desaparece lo que existía para aislar al agente dentro del ThinkCentre (usuarios de Linux, sudoers, candado de corrida, libreta de intentos, limpieza de worktrees). El tope real son los tickets que la Dueña etiqueta y la `concurrency` de cada repo.
- Los logs de Actions son públicos: el reglamento prohíbe imprimir datos sensibles.
- Las llaves de modelos viajan a VMs de GitHub: son exclusivas de la fábrica y tienen tope de gasto en cada proveedor.
- Xipe nunca cocina tickets de su propio repo; sus cambios los escribe Claude en el chat y la Dueña los aprueba.
