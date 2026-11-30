# Security policy

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please do not open a public issue. Report it privately through
[the vulnerability report form](https://github.com/maciejparol/ha-pge-dystrybucja-outages/security/advisories/new)
(**Security → Report a vulnerability**), with the steps to reproduce it and
the impact you see.

- You will get an answer within 7 days.
- A confirmed vulnerability is fixed, or mitigated, within 30 days.
- The advisory is published together with the fix, crediting you unless you
  prefer otherwise.

The integration downloads public data from PGE Dystrybucja and, during
setup, from the GUGiK geocoder. It stores the watched address in Home
Assistant's configuration and sends it nowhere else; reports about leaking
it, or about the dashboard card, are especially welcome.

## Verifying a release

Releases are immutable, and `pge_dystrybucja_outages.zip` carries signed
build provenance: GitHub Actions built it from the tagged commit of this
repository. From v0.1.1 on, each release also includes
`pge_dystrybucja_outages.spdx.json`, a software bill of materials (SPDX) of
what the zip contains, attested for the zip the same way. With the
[GitHub CLI](https://cli.github.com):

```sh
gh release verify v0.1.1 --repo maciejparol/ha-pge-dystrybucja-outages
gh attestation verify pge_dystrybucja_outages.zip --repo maciejparol/ha-pge-dystrybucja-outages
gh attestation verify pge_dystrybucja_outages.zip --repo maciejparol/ha-pge-dystrybucja-outages \
  --predicate-type https://spdx.dev/Document/v2.3
```
