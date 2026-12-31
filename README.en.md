# LeaverProof

[Português](README.md) · [Contract](docs/SCHEMA.md) · [Threat model](docs/THREAT_MODEL.md) · [GitHub Actions](.github/workflows/ci.yml) · [MIT](LICENSE)

**How long did access persist after a departure?** LeaverProof reviews normalized lifecycle evidence for accounts, application sessions, tokens and entitlements. It reconstructs each control independently, measures overlapping exposure, flags new grants and identifies evidence gaps. The CLI is offline and read-only.

## A 30-minute review

The identity provider disabled the account at 10:02 UTC. A portal session remained active until 10:18 and a repository token until 10:12. A storage permission removed at 10:04 was granted again at 10:22 and remained open at review time.

![Four control timelines. A session and token exceed their deadlines. A storage entitlement is granted again at 10:22.](docs/images/timeline.svg)

The union of active intervals is 26 minutes. At least one control was overdue for 21 minutes. The session and token were both overdue between 10:10 and 10:12. That overlap contributes two minutes to the combined total.

## Install and run

Use Python 3.11+ in an isolated environment. Runtime requires only the standard library. Building from source may download build tools.

```bash
git clone https://github.com/felipewatter/leaverproof.git
cd leaverproof
python -m venv .venv
source .venv/bin/activate
python -m pip install .
leaverproof examples/policy.json examples/compliant.json
```

On Windows PowerShell activate with `.\\.venv\\Scripts\\Activate.ps1`. For an offline installation download the release wheel and run `python -m pip install --no-index --no-deps leaverproof-1.0.0-py3-none-any.whl`.

Run `leaverproof examples/policy.json examples/incident.json --json` to reproduce the blocked case and compare it with the [reference report](examples/report.json). Substitute `examples/partial.json` to see missing, stale and discontinuous evidence.

```mermaid
flowchart TD
    P["Control inventory and deadlines"] --> V{"Valid inputs?"}
    E["Initial state and events"] --> V
    V -->|No| I["INVALID · 2"]
    V -->|Yes| C["Separate complete controls from gaps"]
    C --> A["Replay complete controls"]
    A --> R{"Open, late or newly granted?"}
    R -->|Yes| B["BLOCK · 1"]
    R -->|No| Q{"Coverage and observation sufficient?"}
    Q -->|No| U["INCOMPLETE · 3"]
    Q -->|Yes| O["PASS · 0"]
```

## Decision rules

| Rule | Trigger |
|---|---|
| LP01 | Missing stream, partial collection, stale evidence or sequence gap |
| LP02 | Any access still open at review time, even within its deadline |
| LP03 | Any positive duration of exposure beyond the control deadline |
| LP04 | Any new grant after departure, even if closed again |
| LP05 | Minimum observation time has not elapsed |

A verified violation takes precedence over incomplete coverage elsewhere. Metrics count verified controls only. Accept only exit 0 and a valid PASS report. Exit 1 means a violation, 2 invalid input and 3 incomplete review. Reports include aliases and times but omit case and individual reference IDs. Fields ending in Us are integer microseconds.

Use a separately reviewed control inventory. Supply an opaque identifier per employment episode and normalized events from trusted sources. Never use real credentials or session cookies. Keep inputs and reports private. The tool neither contacts identity providers nor revokes access. A pass cannot prove real-world revocation, export completeness or safety outside the declared scope. This experimental project has no independent audit.

## Development

Run `python -m unittest discover -s tests -v` and `python scripts/timeline.py`. Build a wheel in a clean directory with `python -m pip wheel . --no-deps -w dist`. Run `python scripts/smoke.py dist` to verify an isolated installation and all four statuses. Public CI uses synthetic data exclusively.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Session revocation background](https://learn.microsoft.com/en-us/entra/identity/users/users-revoke-access)

Independent project by [Felipe Watter](https://github.com/felipewatter).
