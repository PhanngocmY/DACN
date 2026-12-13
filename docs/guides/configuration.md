# Configuration and operations

[Đăng nhập Moodle và quản trị viên](accounts.md) · [Moodle tích hợp Keycloak](moodle-sso.md)

Start in the repository root. [System overview](../architecture/system-overview.md) describes the service boundaries. [Repository layout](../architecture/repository-layout.md) maps each type of change to its source. This guide covers the configuration used at runtime.

## Which file takes effect?

| Operation                        | Configuration                                                                                                                                                                                                                                              | Local state                                                                  |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Authorization stack              | [Root Compose](../../docker-compose.yml) includes four stacks. OPA, Cedar and Decision API read their stack templates. Decision API also reads the Keycloak environment.                                                                                   | `infrastructure/keycloak/.env`, generated realm and Docker volumes           |
| Standalone authorization service | Select the stack's [Compose file and environment template](../../infrastructure/README.md). Use the service guide for `--env-file` options.                                                                                                                | A standalone project has its own network and volumes.                        |
| Moodle                           | [manage.sh](../../infrastructure/moodle/manage.sh) runs the independent [Moodle stack](../../infrastructure/moodle/docker-compose.yml). [Application config](../../infrastructure/moodle/config/) and [fixtures](../../data/moodle/) belong to that stack. | `infrastructure/moodle/.env`, database, Moodle files and local backups       |
| PostgreSQL                       | [Keycloak DB](../../infrastructure/keycloak/docker-compose.db.yml) and [Moodle DB](../../infrastructure/moodle/docker-compose.db.yml) are fragments beside their parent Compose files.                                                                     | Each project owns its DB volume. Keep the same project name when reusing it. |

For the unified stack, export non-secret overrides in the calling shell, for example `CEDAR_PORT=18182 docker compose config --quiet`. Editing a standalone Cedar, OPA or Decision API `.env` has no effect on the explicit template paths in the root file. The internal URL remains `http://cedar:8182`. If publishing port 18182, set `CEDAR_URL=http://127.0.0.1:18182` only for the native verification client.

To change the Keycloak environment file, export `KEYCLOAK_ENV_FILE` with the same path for both the renderer and Compose. Keep credentials in the private file. A rendered realm contains credentials too. Use `docker compose config --quiet` to validate without printing them.

## Startup and shutdown

1. Run `bash scripts/evaluate.sh --host-only` to check templates, paths and fixtures without a daemon or private configuration.
2. Run `python3 infrastructure/keycloak/scripts/render_realm.py prepare` before `docker compose up -d --build --wait`. Check `docker compose ps` and `curl -fsS http://127.0.0.1:8000/ready` with the default port.
3. Run `python3 scripts/verification/verify_conformance.py --wait --export-evidence`. Save the printed run directory with the change being reviewed.
4. For the LMS, follow the [Moodle guide](moodle-lab.md). Its gateway accepts LAN traffic by default. Set the browser URL for the host before sharing it.
5. Stop the root project with `docker compose down` and Moodle with `bash infrastructure/moodle/manage.sh down`. Both retain named volumes. Back up persistent data before resets or migration.

The full `bash scripts/evaluate.sh` manages its own startup and teardown. Use the individual verification commands against already running services. The option `--clean-volumes` deletes persistent lab data.

## Changing a policy

| Component    | Edit                                                                                                                                                                             | Apply and verify                                                                                                                                                         |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Cedar        | [Schema](../../policies/cedar/schema.cedarschema), [rules](../../policies/cedar/policies.cedar), [shared data](../../data/sample/data.json)                                      | Run the [Rust tests](../../infrastructure/cedar-service/README.md), recreate Cedar to reload its snapshot, then check the decision matrix.                               |
| OPA          | [Rego](../../policies/opa/authz.rego), [HTTP permissions](../../policies/opa/server.rego), shared data                                                                           | Run [Rego tests](../../infrastructure/opa/README.md) and recreate OPA to load new files.                                                                                 |
| Keycloak     | [Realm template and permissions](../../policies/keycloak/README.md)                                                                                                              | Render the import and follow the [existing realm procedure](../../infrastructure/keycloak/README.md#apply-changes-to-a-realm). A startup import skips an existing realm. |
| Decision API | [Configuration defaults](../../src/decision-api/app/config.py), [adapters](../../src/decision-api/app/engines/), [Compose](../../infrastructure/decision-api/docker-compose.yml) | Rebuild after source changes. Check readiness and the [conformance suite](../verification/testing-guide.md).                                                             |

For shared data changes, check role assignments in the Keycloak template and the Moodle fixtures too. Record the rule, expected case and test in the [traceability table](../verification/requirements-traceability.csv). Review [exported results](../../reports/README.md) before retaining evidence.
