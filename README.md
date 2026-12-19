# Xipe

La fábrica de agentes de Erika (daedraMex): convierte los issues que ella firma con
`ready-for-agent` en PRs revisados, para todos sus proyectos. Cada Ticket se cocina en su
propia VM desechable de GitHub Actions.

- Qué se va a construir: [docs/spec/0001-fabrica-multiproyecto.md](docs/spec/0001-fabrica-multiproyecto.md)
- Por qué así: [docs/adr/](docs/adr/)
- Vocabulario: [GLOSSARY.md](GLOSSARY.md)

Hoy el repo contiene el código de la fábrica local que vivía en `tools/factory` de
commerce-platform (con su historia) y su runbook en [docs/factory.md](docs/factory.md).
Esa fábrica local se retira cuando la Tienda cocine en Xipe.

Xipe no cocina tickets de su propio repo: sus cambios los escribe Claude en el chat y los
aprueba Erika.

## Pruebas

```bash
uv sync --locked
uv run --locked pytest -q
```
