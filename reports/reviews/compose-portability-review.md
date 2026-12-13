# Docker Compose Portability Review

## Scope & Structure

The repository defines one unified Compose project for **Decision API**, **Keycloak**, **OPA**, and **Cedar**, plus an independent Compose project for **Moodle LMS**. PostgreSQL definitions for Keycloak and Moodle live in `docker-compose.db.yml` inside their respective stacks, referenced via `extends` by each stack's primary `docker-compose.yml` while keeping internal database networks and volumes owned by the stack. All existing service, project, network, and volume names are preserved. See [Root Compose](../../docker-compose.yml), [Keycloak Compose](../../infrastructure/keycloak/docker-compose.yml), and [Moodle Compose](../../infrastructure/moodle/docker-compose.yml).

## Findings & Fixes

| Issue | Resolution |
| :--- | :--- |
| Identical YAML behaves differently across Compose versions | Compose **2.20.3** reports an `authz_net` network conflict when merging stacks via `include`. Compose **2.32.4** and **5.8.1** resolve the config cleanly. Preflight script `scripts/check-compose.sh` uses `2.32.4` as the verified minimum baseline and warns clearly on older plugins. |
| Rendered bind-mount JSON differs across versions | Compose `2.32.4` omits `create_host_path: false` in rendered JSON output. Infrastructure tests accept omitted `false` while continuing to reject `true`. |
| Clean checkout lacks local `.env` and rendered realm | `bash scripts/check-compose.sh` validates root Compose with the Keycloak `.env.example` template and each stack independently. `render_realm.py prepare` generates `.env` and the realm import file before startup. |
| Renderer vs. Compose `.env` parsing discrepancies | Both the renderer and Keycloak verifier read `.env` through Docker Compose so quoted values, special characters, and exported overrides behave identically. Tests assert exact rendered values inside the JSON realm. |
| Docker reports Decision API healthy before engines are ready | Container healthcheck targets `/ready`, returning HTTP `503` whenever any downstream engine is unavailable. Engine probes run concurrently; `/health` remains available for diagnostics. |
| Host API tests depended on container directories/packages | The API creates the audit directory at startup after reading runtime settings. ASGI tests execute directly on Python 3.12 with temporary audit paths. |
| Git checkout on Windows could convert shell scripts to CRLF | `.gitattributes` enforces LF line endings for `*.sh`, including Moodle bootstrap and cron scripts running inside Linux containers. |

Docker Compose resolves paths inside `include`-ed stacks relative to each included stack's `project_directory`. Because policies and rendered realms use bind mounts, the Docker Engine must have filesystem access to the checkout. On Docker Desktop, use Linux containers and run Bash commands from an environment that can access the checkout. See [Compose include](https://docs.docker.com/reference/compose-file/include/) and [Compose bind mounts](https://docs.docker.com/reference/compose-file/services/#volumes).

## Cross-Machine Verification Procedure

From a clean checkout containing all deliverable files:

```bash
docker compose version
bash scripts/check-compose.sh
bash scripts/run-tests.sh

# Prepare and start the authorization platform
python3 infrastructure/keycloak/scripts/render_realm.py prepare
docker compose up -d --build --wait

# Configure and start Moodle LMS if no local .env exists yet
bash infrastructure/moodle/manage.sh configure
bash infrastructure/moodle/manage.sh demo
```

Local `.env` files and rendered realms are intentionally gitignored and regenerated per machine. Runtime state lives in named Docker volumes; migrating populated data across hosts requires backup/restore procedures targeting the same Compose project. See [Moodle Lab Guide](../../docs/guides/moodle-lab.md) and [Keycloak Realm Lifecycle](../../infrastructure/keycloak/README.md#apply-changes-to-a-realm).

## Verification Summary

- All six Compose configurations validated cleanly on **Compose 2.32.4** and **5.8.1** inside a clean copy with spaces in its directory path, both before and after running `prepare`.
- **34 host tests passed** on Python **3.12** with pinned `pyproject.toml` dependencies, including HTTP `503` readiness behavior when an engine is unavailable and HTTP `200` recovery.

These portability checks validated Compose config resolution on Linux x86-64. Full image builds, DB connections, realm import, and live smoke tests require an accessible Docker daemon. All uncommitted workspace changes must be committed to Git before cloning from remote for clean-machine acceptance (`NFR-03`).
