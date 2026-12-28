# Reporting security issues

Dharana is in development. Include the affected commit or version and
whether you used the local trial or a custom deployment. There are no
maintained release branches yet.

## Private contact

While the repository is private, use an existing private channel with the
maintainer. If you have no such channel, withhold sensitive details until
a verified contact is listed here.

## What to send

Use the subject `Dharana security`. Describe the affected component,
expected behavior, observed impact and minimal steps using synthetic data.
Include a safe way to follow up. For a possible isolation failure, use
only disposable accounts you control.

Keep reports and proposed fixes out of public issues, pull requests and
CI logs. Omit access tokens, keys, real memory records and personal data.
If a credential leaked, revoke or rotate it before reporting.

Coordinate disclosure privately with the maintainer while the issue is
investigated and a fix is prepared. See the
[security architecture](docs/SECURITY.md) for the trust boundaries.
