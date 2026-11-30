# Security Policy

## Reporting a problem

If you find a security problem, please **do not open a public issue**. Contact the repository owner, Islam Md Saiful, or the Project Manager, Shrestha Sujan, directly. Include what you found, how to reproduce it and what could be affected. We aim to reply within three days.

## How the system protects data

- Passwords are stored only as salted PBKDF2 hashes.
- Sessions use a signed, HTTP-only cookie that expires after the configured period (`SESSION_MAX_AGE_SECONDS`).
- Every request is checked for the user’s role on the server.
- All input is validated before it reaches the business logic; database queries are parameterised.
- Location used for attendance is compared with the room and never stored.
- Sensitive administrative actions are recorded in the audit log.

## Before running on a public server

- Set a long random `SECRET_KEY` and `HTTPS_ONLY_COOKIES=true`.
- Set `DEMO_PASSWORD`, or do not load the sample data, so the documented demo password cannot be used.
- Never commit `.env` files, database files or real student data.
