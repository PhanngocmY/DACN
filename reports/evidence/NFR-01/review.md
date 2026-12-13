# Evidence Review: Production Isolation & Secret Hygiene (`NFR-01`)

> **Verification Method (SRS 3.4):** Configuration/source review + automated host-side tests  
> **Review Date:** 2026-12-11

## 1. Implemented Technical Safeguards

1. **Network isolation & controlled host bindings:**
   - All four authorization stacks (`decision-api`, `keycloak`, `opa`, `cedar-service`) bind strictly to loopback `127.0.0.1` (`8000`, `8081`, `8181`, `8182`).
   - The standalone `moodle` gateway defaults to `0.0.0.0:8080` for local LAN lab access (overridable to `127.0.0.1` via `MOODLE_BIND_IP` in `.env`).
   - Both databases (`keycloak/db`, `moodle/db`) reside exclusively on `internal: true` Docker networks (`keycloak_backend`, `backend`) with zero ports exposed on the host.
2. **Zero production endpoints & zero real personal data:**
   - The lab realm is isolated under `k6-lab` at `http://localhost:8081`; all 6 synthetic accounts use RFC 2606 `.invalid` email addresses (`*@lab.invalid`) in compliance with the 2025 Personal Data Protection Law.
   - No connections exist to any live university curriculum portal, Keycloak, or Moodle deployment.
3. **No real secrets committed to Git:**
   - [infrastructure/keycloak/config/realm-template.json](../../../infrastructure/keycloak/config/realm-template.json) contains only placeholders (`${KEYCLOAK_CLIENT_SECRET}` and `${KEYCLOAK_LAB_USER_PASSWORD}`).
   - [infrastructure/keycloak/scripts/render_realm.py](../../../infrastructure/keycloak/scripts/render_realm.py) and [infrastructure/moodle/scripts/configure.py](../../../infrastructure/moodle/scripts/configure.py) generate randomized passwords into `.env` (mode `0600`, ignored by `.gitignore`).

## 2. Automated Verification

```bash
python3 -m unittest discover -s tests -p test_infrastructure.py -v
python3 -m unittest discover -s tests -p test_policy_conformance.py -v
```

- `test_all_stacks_have_uniform_layout_hardening_and_loopback_ports`: verifies loopback port bindings on all authorization stacks, `internal: true` database isolation, and container hardening (`no-new-privileges:true`, `read_only: true`, `cap_drop: [ALL]`).
- `test_nfr01_no_hardcoded_lab_secrets_in_tracked_config_and_policies`: statically scans `policies/`, `infrastructure/`, and `src/` to confirm **0 hardcoded secrets**.
