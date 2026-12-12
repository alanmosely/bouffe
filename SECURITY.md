# Security and privacy

Bouffe is intended for a trusted household. Use one private instance per household. Keep the desktop service on loopback and the shared service behind private HTTPS. Do not expose desktop mode or an unauthenticated proxy to a network.

## Access

- A paired device is a household editor. It can see notes, family preferences, ratings and groceries, change entries and export the cookbook. Sign out on shared devices.
- Use different random values for the server password and each enabled API role. Keep unused roles blank. Read access includes kitchen notes. Planning credentials can request private family details. Only trusted clients should receive plan write access.
- Treat imported text as untrusted content. Review every import and the scope of an assistant request. Only paste recipes or notes into services where you intend to share them.
- Keep `.env`, data, photos, archives, device screenshots, logs and backups out of public repositories. Review the actual release archive and repository history before sharing.
- Keep backups in a private location separate from the server. Practise restoring them. Device sessions are stored in the database and excluded from portable backups.

## Reporting a problem

Use the repository's private vulnerability reporting channel if available. Otherwise ask a maintainer for a private contact method without posting technical details. Include the affected release, deployment mode, expected behaviour and a minimal example using fictional data. Do not include tokens, a real cookbook, personal screenshots or live server addresses.
