# Security and release notes

## Release status

This repository is a staged, curated snapshot and is not yet a complete runnable release. It contains authentication/configuration code, generic core utilities, a retry utility, a skill metadata registry, and four common skill definition bundles with schemas and fictional placeholder examples. The original development repository remains private.

## Data excluded from this snapshot

- Patient-level records, EHR exports, report identifiers, and clinical source documents.
- Raw or pseudonymized clinical datasets and derived case bundles.
- Internal meeting notes, handoff materials, experiment logs, and non-public operational documents.
- Local databases, uploads, environment files, credentials, and generated outputs.

The original frontend data files were reviewed and excluded because they contained patient-linked identifiers, clinical report text, and timestamped laboratory histories. They must not be copied into this repository. Any future demo data must be newly generated synthetic data.

## Authentication requirements

- No built-in signing secret or shared demo password is provided.
- Set AUTH_SECRET to a long, randomly generated value before issuing tokens.
- SEED_PASSWORD is optional; demo accounts are not seeded when it is empty.
- Never commit a populated .env file or production credentials.
- The frontend login page does not expose demo usernames, password hints, or quick-login buttons.

## Scope and limitations

The reviewed additions beyond authentication/configuration are generic error-code, exception, ID-generation, transient-retry, and skill-metadata utilities, plus four common skill bundles containing only manifests, JSON schemas, and fictional placeholder examples. The retry utility intentionally avoids logging raw provider exception messages because they may echo request fragments. No patient-level case content, production prompts, or clinical source corpus is included. Clinical domain schemas, evidence construction, guideline retrieval, database-backed learning, and patient-facing workflow modules remain excluded pending further review. The full test suite has not been run in this portfolio repository. Do not treat this snapshot as deployment-ready or as a clinically validated system.

Before any public release, review the complete staged tree for sensitive data, secrets, third-party license obligations, and authorization to redistribute each included component.
