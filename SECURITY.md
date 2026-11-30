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
