# Repository Layout & Naming Conventions

## Directory Boundaries

| Directory | Contents | Edit here when |
| :--- | :--- | :--- |
| [`src/`](../../src/README.md) | Decision API, Cedar Rust service, Moodle plugin and Keycloak theme | Changing API behavior, engine adapters, audit logging, or Cedar startup/evaluation logic |
| [`policies/`](../../policies/README.md) | Executable policies and schemas for Keycloak, OPA, and Cedar | Updating allow/deny authorization rules |
| [`infrastructure/`](../../infrastructure/README.md) | Deployment definitions: Docker Compose files, Dockerfiles, `.env.example`, and stack-specific scripts | Updating images, ports, networks, bind mounts, bootstrap, backup, or Moodle configuration |
| [`scripts/`](../../scripts/README.md) | Host test entry points, live HTTP conformance runners, and benchmark scripts | Updating verification workflows, evidence export, or benchmark execution |
| [`tests/`](../../tests/README.md) | All Python host tests for the API, policies, Compose, Moodle, SSO and repository layout | Adding or tightening automated assertions |
| [`data/`](../../data/README.md) | `sample/` holds shared data and expected decisions, `moodle/` holds course content and subject IDs, and `examples/` holds ZIP references | Updating shared lab fixtures or test cases |
| [`docs/`](../README.md) | Architecture, specifications, operational guides, verification docs, and planning | Updating system documentation, interface contracts, or plans |
| [`reports/`](../../reports/README.md) | Comparison reports, review findings, acceptance checklist, and per-requirement evidence | Recording test runs, benchmarks, or audit reviews |

The Keycloak renderer combines [realm settings](../../infrastructure/keycloak/config/), [permissions](../../policies/keycloak/) and private credentials. It writes the import under `infrastructure/keycloak/.runtime/`. Moodle, OPA and Cedar mount `data/sample/data.json` read-only. All tools in `scripts/verification/` consume the single shared `cases.yaml` for comparison.

## File lifecycle

| Content | Location | Change control |
| --- | --- | --- |
| Source, policy and deployed templates | `src/`, `policies/`, `infrastructure/<stack>/` | Review the implementation together with its tests. Keep database fragments beside their service Compose file. |
| Architecture and operations | `docs/architecture/`, `docs/guides/` | Update the affected contract or [configuration guide](../guides/configuration.md) with the code. |
| Assignment and expected behavior | `docs/specifications/`, `data/sample/` | Catalog original files by checksum. Keep the original binaries private. Change expected decisions only with an identified requirement. |
| Credentials, imports and backups | [Account guide](../guides/accounts.md) and stack-local `.env`, `.runtime/`, `backups/` | Generate locally and transfer backups privately. |
| New exports | `reports/runs/<UTC timestamp>-<unique suffix>/` | One directory per evaluation. Git ignores this workspace. |
| Review and acceptance | `reports/reviews/`, `reports/evidence/` | Retain selected synthetic evidence with a review and [requirement mapping](../verification/requirements-traceability.csv). |

When moving a file, update the consuming code, Compose mounts, links, and implementation, test and evidence paths in the mapping. Run `bash scripts/evaluate.sh --host-only` before deploying. See [System Overview](system-overview.md) and [Authorization Design](authorization-design.md).

## Naming Conventions

| Artifact Type | Convention | Examples |
| :--- | :--- | :--- |
| Primary Compose file | `docker-compose.yml` at repo root or stack root | [Root Compose](../../docker-compose.yml) · [Moodle Compose](../../infrastructure/moodle/docker-compose.yml) |
| Compose fragment | `docker-compose.<role>.yml` extended by the primary Compose file | [Keycloak PostgreSQL](../../infrastructure/keycloak/docker-compose.db.yml) |
| Dockerfiles | `docker/<role>.Dockerfile` inside the stack (`<name>.Dockerfile.dockerignore` if custom ignore needed) | [Moodle Gateway](../../infrastructure/moodle/docker/gateway.Dockerfile) |
| Component directories & Markdown docs | Lowercase English kebab-case; `README.md` serves as directory index | `decision-api/`, `system-overview.md` |
| Python modules & shell CLIs | Python uses `snake_case` (tests prefixed with `test_`); shell scripts use `kebab-case` | `verify_conformance.py`, `test_decision_api.py`, `run-tests.sh` |
| Tool-standard or original assignment files | Preserve upstream tool or original specification filenames | `Cargo.toml`, `pyproject.toml`, `.env.example`, original SRS `.docx` |

Docker Compose auto-discovers `docker-compose.yml` when invoked in the target directory. This repository standardizes on `docker-compose.yml` across every stack (note that Docker prioritizes `compose.yaml` if both coexist). See [Docker Compose file discovery](https://docs.docker.com/compose/intro/compose-application-model/#the-compose-file).

## Running Verification

- Run `bash scripts/run-tests.sh` for all host-side test suites (uses example environment files and leaves local credentials untouched).
- Run `scripts/verification/` scripts for live HTTP conformance and benchmarking once the authorization stack is running.
- Run `bash infrastructure/moodle/manage.sh test` for live Moodle smoke tests.

See the [Testing & Verification Guide](../verification/testing-guide.md).
