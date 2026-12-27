# Security Policy

## Reporting a Vulnerability

Report security vulnerabilities privately using GitHub's Private
Vulnerability Reporting feature on this repository:

1. Go to the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Describe the issue, affected version(s), and reproduction steps.

Do not open a public GitHub issue for a security vulnerability.

If Private Vulnerability Reporting is not yet enabled on this repository,
open a regular issue asking a maintainer to enable it, without including
any vulnerability details in that issue.

## Supported Versions

This project is pre-1.0. Security fixes are made against the latest
released version on the `main` branch; there is no long-term support branch
at this time.

## Scope

In scope: the gateway (`server/`), the web UI (`client/`), and the Docker
images and Compose configuration in this repository.

Out of scope: vulnerabilities in third-party inference engines themselves
(Ollama, llama.cpp, KoboldCpp, LM Studio, Jan) - report those upstream.
