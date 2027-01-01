# Security

Use GitHub private vulnerability reporting if enabled. Otherwise request a private contact channel from the maintainer without including details publicly. Never attach keys, customer records, prompts or raw provider responses.

Use separate local and provider credentials. Revoke exposed keys and replace them in your secret manager. Keep the local API off public networks. Use trusted callables only. Tool permissions do not isolate Python code. Use an application-owned private directory for SQLite. Stored text is unencrypted and removing rows cannot guarantee erasure from backups or disk. Keep sensitive data out of examples and use history replay only with consent.
