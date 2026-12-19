# Configuración de cada proyecto (`xipe.toml`)

Cada repo conectado a Xipe declara en `xipe.toml`, en su raíz, cómo quiere que se cocinen sus tickets. El archivo es una Ruta protegida: la fábrica nunca lo puede cambiar.

Un repo sin `xipe.toml` usa los valores por defecto: Nivel de aprobación `duena`, Figma obligatorio y un solo Check, `scripts/check.sh`, para todo el repo.

```toml
[project]
name = "CV"              # nombre visible en Telegram y en el tablero
approval = "automatico"  # "automatico" o "duena" (por defecto)
figma = true             # los tickets de interfaz necesitan link de Figma

[models]                 # opcional; estos son los valores por defecto
builder = "deepseek/deepseek-flash"
strong_builder = "deepseek/deepseek-v4-pro"
reviewer = "anthropic/claude-sonnet-5-5"   # debe ser de otra familia que los Constructores

[paths]
protected = ["src/content/"]   # se SUMAN a las Rutas protegidas base; no se pueden quitar
sensitive = ["src/lib/auth/"]  # la Dueña las lee completas; nunca se fusionan solas

[[areas]]                # opcional; sin Áreas, un Check para todo el repo
name = "web"
paths = ["web/", "packages/"]  # carpeta (termina en /), archivo exacto o patrón con *
check = "web/scripts/check.sh"
port = 3000                    # opcional
reports = ["web/test-results"] # opcional: carpetas que explican un fallo
```

**Rutas protegidas base** (todas las aplican, están en `src/factory/project.py`): `xipe.toml`, `.github/`, `.opencode/`, `docs/adr/`, `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`, `.pre-commit-config.yaml`, la configuración de pruebas y de lint (`conftest.py`, `pytest.ini`, `ruff.toml`, `eslint.config.*`…), Lighthouse (`lighthouserc*`), las configuraciones de OpenCode, cada Check declarado, y los manifiestos y lockfiles (`package.json`, `package-lock.json`, `pnpm-lock.yaml`, `uv.lock`…), que solo se desbloquean con la etiqueta de dependencias.

Una configuración inválida detiene todo con el campo y el motivo, por ejemplo `xipe.toml: paths.protected[0]: cannot remove a path; a project can only add protected paths`.

Ejemplo completo: [`commerce-platform.xipe.toml`](commerce-platform.xipe.toml), que reproduce las reglas de la fábrica actual de la Tienda.
