# BuildChecked (working name)

Can a stranger build your device from your files? A build check reads a public hardware repository and reports
what would stop a first build: where it is, what it is, and how to fix it.

Page: https://juw12.github.io/buildchecked/

- **Free first pass**: a script answers on a GitHub form in a few minutes.
  [Run it](https://github.com/juw12/buildchecked/issues/new?template=free-pass.yml).
- **Full check, 29 USD**: read and signed by an engineer, within 3 days. No finding, no fee. Paid checks are not
  open yet; [ask for a slot](https://github.com/juw12/buildchecked/issues/new?template=full-check.yml).

A build check reads files. Nothing is printed, assembled, flashed or tested, and it is not a certificate or a
safety assessment.

## Sample reports

The checker's own three designs, checked from their public files on 12 Dec 2026. Juwen Lie reviewed and signed off on all three reports on 14 Dec 2026.

| Device | Findings | Report |
|---|---|---|
| Earshot, a sound-dose tag | 6 | https://juw12.github.io/buildchecked/reports/earshot.html |
| Thrum, a fit model of a health band | 5 | https://juw12.github.io/buildchecked/reports/thrum.html |
| Clink, a pocket pet | 2 | https://juw12.github.io/buildchecked/reports/clink.html |

## Run the first pass yourself

    python tools/buildcheck.py path/to/your/project

Standard-library Python 3. It reads files and runs none of your code.

`tools/measure_step.py` measures every solid and every gap in an assembly STEP file. It needs
`pip install cadquery-ocp-novtk`.

## What is in here

| Path | What |
|---|---|
| `tools/buildcheck.py` | The first pass |
| `tools/measure_step.py` | Gaps and overlaps in an assembly STEP file |
| `tools/free_pass_job.py`, `.github/workflows/free-pass.yml` | Answers a "free first pass" form |
| `docs/` | The page, the method and the sample reports, with the raw output each report was written from |

## Status

A launch test. Nobody has paid for a check. The price, the terms and the name may change.

## Licence

MIT, see `LICENSE`.
