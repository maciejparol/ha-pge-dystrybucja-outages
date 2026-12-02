# Security policy

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please do not open a public issue. Report it privately through
[the vulnerability report form](https://github.com/maciejparol/ha-poland-power-outages/security/advisories/new)
(**Security → Report a vulnerability**), with the steps to reproduce it and
the impact you see.

- You will get an answer within 7 days.
- A confirmed vulnerability is fixed, or mitigated, within 30 days.
- The advisory is published together with the fix, crediting you unless you
  prefer otherwise.

The integration downloads public outage data from the distribution system
operators. During setup the address is looked up in the public GUGiK
geocoder, the plot under the house in GUGiK's land register by its
coordinates, and its locality at the operators, to suggest one; TAURON
Dystrybucja also receives the house number once, to find its id of the
house. Enea Operator's search receives the names of the locality and its
commune until the address's district is known; Energa Operator and Stoen
Operator receive nothing about it. Afterwards only the
operator's region, commune or district is asked for. The
address is stored in Home Assistant's configuration and sent nowhere else;
reports about leaking it, or about the dashboard card, are especially
welcome.

## Secrets

The project keeps no secrets of its own. Workflows use only the token of
each run, read-only by default and widened per job only as far as the job
needs; releases are attested with GitHub's OIDC identity, not with a stored
key. Secret scanning with push protection is enabled, and a pre-commit hook
rejects private keys. A secret needed in the future is stored as an
environment secret available to the one job that needs it, and replaced
when anyone who could read it leaves.

## Dependencies and code analysis

- Dependabot reports vulnerable dependencies. One in what a release ships,
  the card's production dependencies, is fixed before the next release, and
  within 30 days if it is rated high or critical; one in a development tool
  is fixed with the next update of that tool.
- A dependency must have an OSI-approved license.
- CI blocks a change with any finding of ruff's security rules
  (flake8-bandit), of the zizmor audit of the workflows, or of mypy. CodeQL
  analyses every pull request; its alerts are fixed before the next release.

## Security assessment

What is at stake is the watched address, which is personal data, and the
Home Assistant instance the integration runs in.

| Attack surface | How it is handled |
| --- | --- |
| Data from the operators' services and from GUGiK: JSON and free text from outside | Read as untrusted: an entry that cannot be read is skipped, never fatal. Every operator's readers of entries and texts, and of house numbers, are fuzzed in CI. At worst, wrong outages are shown. |
| The WebSocket command that feeds the card | Only for authenticated Home Assistant users, read-only, and only for devices of this integration. |
| The dashboard card | Renders the operators' texts through Lit templates, which escape them; it never injects HTML. |
| The release | Built by GitHub Actions from the tagged commit, with actions pinned by commit hash and hardened runners, and signed provenance. Nothing is installed at runtime. |
| The CI | No workflow runs code from a pull request with write permissions or secrets; zizmor audits the workflows. |

The threats considered are a malicious or compromised operator service, the
address leaking beyond what is described above (diagnostics redact it), a
compromised dependency or action, and injection into CI.

## Verifying a release

Releases are immutable, and `poland_power_outages.zip` carries signed
build provenance: GitHub Actions built it from the tagged commit of this
repository. From v0.1.1 on, each release also includes
`poland_power_outages.spdx.json`, a software bill of materials (SPDX) of
what the zip contains, attested for the zip the same way. With the
[GitHub CLI](https://cli.github.com):

```sh
gh release verify v0.1.1 --repo maciejparol/ha-poland-power-outages
gh attestation verify poland_power_outages.zip --repo maciejparol/ha-poland-power-outages
gh attestation verify poland_power_outages.zip --repo maciejparol/ha-poland-power-outages \
  --predicate-type https://spdx.dev/Document/v2.3
```
