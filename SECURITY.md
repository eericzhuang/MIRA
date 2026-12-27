# Security and release notes

## Release status

This repository is a staged, curated snapshot and is not yet a complete runnable release. It contains authentication token/configuration primitives, generic core utilities, a retry utility, metadata-only trace primitives, a skill metadata registry and constrained skill-bundle loader, plus four common skill definition bundles with schemas and fictional placeholder examples. The original development repository remains private.

## Data excluded from this snapshot

- Patient-level records, EHR exports, report identifiers, and clinical source documents.
- Raw or pseudonymized clinical datasets and derived case bundles.
- Internal meeting notes, handoff materials, experiment logs, and non-public operational documents.
- Local databases, uploads, environment files, credentials, and generated outputs.

The original frontend data files were reviewed and excluded because they contained patient-linked identifiers, clinical report text, and timestamped laboratory histories. They must not be copied into this repository. Any future demo data must be newly generated synthetic data.

## Authentication requirements

- No built-in signing secret or shared demo password is provided.
- Set AUTH_SECRET to a long, randomly generated value before issuing tokens.
- Never commit a populated .env file or production credentials.
- A production client should use an appropriately secured session design (for example, Secure, HttpOnly, SameSite cookies) rather than exposing bearer tokens to browser JavaScript storage.
- The account database service, demo-account seeding implementation, and frontend login UI are excluded from this snapshot. The original login UI persisted bearer tokens in localStorage; it was not suitable as a standalone production authentication example and was not migrated.

## Reviewed design risks in the source repository

The original LLM client records provider exception text in trace records in some request paths. Provider errors can echo request fragments; therefore the original client and its trace persistence path have not been copied. This portfolio snapshot instead includes a standalone metadata-only trace helper that records operation, model, duration, success, and exception class, without accepting raw prompts, completions, or exception messages.

The original account service includes hard-coded demo staff identities and creates patient accounts from local case IDs. That account service and the API router are not included here. The API router also exposes case, document, fact, workflow, result, and review endpoints that return case-linked content. The original LangGraph nodes join patient context, prior consultation history, guideline retrieval, physician feedback, and generated answers; they remain excluded pending a data-flow and authorization review.

The original skill loader accepts manifest-provided schema filenames and reads those paths without constraining them to the skill directory. It also silently overwrites duplicate skill names and has no per-file size limit. This snapshot does not copy that implementation. Its replacement uses safe YAML parsing with duplicate-key rejection, confines schema paths to each skill directory, rejects symbolic links and oversized resources, validates schema definitions, rejects duplicate skill names, and reports sanitized per-file errors.

## Scope and limitations

The reviewed additions beyond authentication/configuration are generic error-code, exception, ID-generation, transient-retry, metadata-only trace, skill metadata, and constrained loader utilities, plus four common skill bundles containing only manifests, JSON schemas, and fictional placeholder examples. The retry utility intentionally avoids logging raw provider exception messages because they may echo request fragments. No patient-level case content, production prompts, or clinical source corpus is included. Clinical domain schemas, evidence construction, guideline retrieval, database-backed learning, and patient-facing workflow modules remain excluded pending further review. The isolated tests and CI validate only this curated subset; they do not establish clinical safety, deployment readiness, or security of the original application.

## License and authorization

The source repository contains an MIT license, but team authorization for this curated repository's redistribution terms has not yet been independently confirmed. Keep this repository private until the project team confirms the applicable license and approves the release scope. Do not treat the presence of a copied LICENSE file as proof of that approval.

## Release checklist

Before any public release:
- Review the complete staged tree for sensitive data, secrets, and hidden/generated files.
- Confirm third-party license obligations and team authorization to redistribute every included component, including the selected license.
- Run the isolated snapshot tests in a clean environment and review the CI result.
- Verify that authentication, API access controls, logging, and data-retention behavior are appropriate for the actual deployment context.
