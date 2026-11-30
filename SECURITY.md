# Security policy

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please do not open a public issue. Report it privately through
**Security → Report a vulnerability** on GitHub, with the steps to reproduce
it and the impact you see. You will get an answer within a week, and a fix
or a mitigation as soon as one is ready.

The integration downloads public data from PGE Dystrybucja and, during
setup, from the GUGiK geocoder. It stores the watched address in Home
Assistant's configuration and sends it nowhere else; reports about leaking
it, or about the dashboard card, are especially welcome.
