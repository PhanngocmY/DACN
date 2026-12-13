# Keycloak Authorization Services

[authorization-settings.json](authorization-settings.json) defines resources, scopes, role policies and permissions for the client `k6-decision-api`. Compare these rules with [OPA](../opa/) and [Cedar](../cedar/) using [the same cases](../../data/sample/cases.yaml).

| Change                                                    | Source                                                                                                                                                     |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Realm roles, user assignments and API client              | [Realm template](../../infrastructure/keycloak/config/realm-template.json)                                                                                 |
| OAuth client and callback                                 | [Moodle client](../../infrastructure/keycloak/config/moodle-client.json)                                                                                   |
| Mapping between Moodle usernames and Keycloak subject IDs | [Synthetic subjects](../../data/moodle/subjects.json)                                                                                                      |
| Generate a private import                                 | [Renderer](../../infrastructure/keycloak/scripts/render_realm.py) and [reload procedure](../../infrastructure/keycloak/README.md#apply-changes-to-a-realm) |

Use `bash scripts/run-tests.sh` to check the role references and expected decisions. Generated realm files in `infrastructure/keycloak/.runtime/` contain local credentials.
