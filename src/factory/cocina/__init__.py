"""Xipe's Cocina: three disposable machines per ticket (cocinar, verificar, entregar).

Each machine is one ``xipe`` subcommand run by a job of the reusable workflow in
``.github/workflows/cocina.yml``. They pass files to each other as workflow artifacts:

- ``cocinar`` (model keys, read-only token, no Bot): runs the Constructor and the
  checks and writes ``patch.diff``, ``DECISIONS.md``, ``checks.log`` and
  ``result.json``.
- ``verificar`` (no secrets): applies the patch on a clean checkout, rejects
  protected paths with Xipe's code, reruns the checks and writes ``verdict.json``.
- ``entregar`` (Bot token, no models, never runs repo code): commits as the Bot on
  ``nf/<n>-<slug>`` and opens the PR, or comments on the issue why it did not.
"""
