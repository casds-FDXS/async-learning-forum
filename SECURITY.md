# Security Policy

## Supported use

This project is a local classroom demonstration. It is not designed for direct public-internet deployment.

## Reporting a vulnerability

Do not open a public issue for suspected vulnerabilities or exposed credentials. Contact the repository owner privately through GitHub and include a concise reproduction and impact description. Rotate any exposed credential immediately; repository history may need rewriting before disclosure.

## Deployment guidance

Use HTTPS, a production WSGI/ASGI server, strong unique environment secrets, a restricted origin list, authenticated users, shared rate limiting, and a production database before exposing the service to untrusted users.
