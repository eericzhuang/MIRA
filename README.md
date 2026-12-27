# MIRA — Clinical LLM Decision-Support Research

MIRA is a collaborative research and engineering project exploring structured clinical reasoning, evidence-grounded diagnostic support, and systematic evaluation of LLM-assisted workflows.

> **Research prototype only.** MIRA is not a clinically validated medical device. Model outputs can be incomplete or incorrect and must not be used as a substitute for professional medical judgment.

## Project overview

MIRA investigates how language-model systems can support structured diagnostic workflows while keeping evidence, uncertainty, and human review visible. The system combines workflow orchestration with evaluation tooling so that changes to prompts and decision policies can be assessed systematically rather than judged from isolated examples.

## Research and engineering areas

- **Structured clinical workflows:** Organizes case context, follow-up questions, evidence, and diagnostic hypotheses into explicit stages.
- **Evidence-aware reasoning:** Makes supporting, conflicting, and missing evidence easier to inspect alongside model-generated suggestions.
- **Evaluation and replay:** Supports repeatable scenario replay and controlled comparisons across workflow variants.
- **Reliability safeguards:** Explores guardrails intended to reduce anchoring and unsupported diagnostic escalation.
- **Human oversight:** Keeps qualified reviewers in the loop; generated hypotheses and recommendations are reviewable outputs, not autonomous decisions.

## Selected contributions

My work on this collaborative project has included:

- LLM evaluation and case-replay infrastructure for repeatable experiments.
- Prompt and workflow guardrails addressing anchoring behavior.
- Traceability for decision-time context, including inspection of information supplied to the model.
- Controlled ablation workflows and regression checks for evaluating changes.
- Analysis of failure modes and iteration on evidence presentation.

MIRA is a team project. This summary describes areas I contributed to and does not claim sole authorship of the full platform, its underlying research, or results produced by collaborators.

## Evaluation approach

The research emphasizes reproducibility and comparative evaluation:

1. Define a consistent set of approved, de-identified or synthetic evaluation scenarios.
2. Replay scenarios across controlled system variants.
3. Compare workflow behavior and error categories.
4. Use ablations to isolate the effect of individual workflow or prompt changes.
5. Review regressions and limitations before accepting changes.

Quantitative findings are not reproduced in this portfolio snapshot. Any external reporting of results should include the evaluation population, split methodology, uncertainty, limitations, and the project team's approval for release.

## Technology

The full research system uses Python-based backend and LLM workflow components, LangGraph orchestration, FastAPI services, structured evaluation tooling, and a browser-based interface. This curated subset does not include the API server or LLM execution path. The system has been developed to work with Qwen through an OpenAI-compatible API and supports PostgreSQL-backed persistence.

## Current snapshot status

This repository is a reviewed portfolio snapshot, not a mirror of the private development repository and not yet a complete, standalone runnable release. It currently contains authentication token/configuration primitives, generic core utilities, a privacy-conscious transient-provider retry utility, metadata-only LLM trace primitives, an in-process skill metadata registry, a constrained skill-bundle loader, and four common skill definition bundles (manifests, schemas, and fictional placeholder examples). The isolated snapshot test suite is run by GitHub Actions using the limited dependencies in `backend/requirements-dev.txt`. The database-backed account service and demo-account seeding code are also excluded. The frontend UI is omitted because its login integration depends on API routes that are not included in this snapshot. Clinical domain models, the original LLM client, evidence, database, patient-facing workflows, and clinical orchestration remain excluded. See [SECURITY.md](SECURITY.md) for release checks.

## Local validation

```bash
python -m pip install -r backend/requirements-dev.txt
cd backend
PYTHONPATH=. python -m pytest -q
```

## Privacy and release scope

- Patient-level records, EHR exports, report identifiers, and clinical source documents are excluded.
- Internal meeting notes, handoff materials, experiment logs, and non-public operational documents are excluded.
- Credentials, local environment files, databases, and generated datasets are excluded.
- Any demonstration scenarios included in a future source release must be synthetic and independently checked.
- The original private development repository remains the source of truth for ongoing team work.

## License and attribution

See [LICENSE](LICENSE). MIRA is a collaborative project; contributions and project ownership remain with their respective authors and collaborators. This portfolio snapshot does not imply that the repository owner independently created the entire platform.
