#!/usr/bin/env bash
# Two isolated projects. Never reuse the standalone Moodle DB or Keycloak import volume.
set -euo pipefail
cd "$(dirname -- "${BASH_SOURCE[0]}")/.."
export MOODLE_BIND_IP=127.0.0.1 MOODLE_PORT=18080 MOODLE_URL=http://127.0.0.1:18080
export KEYCLOAK_HOSTNAME="$MOODLE_URL"
export API_BIND_IP=127.0.0.1 API_PORT=18000 LAB_SUBJECT_MODE=false
export K6_ISSUER="$MOODLE_URL/realms/k6-lab"
export KEYCLOAK_REALM_IMPORT=./.runtime/sso/k6-lab-realm.json
export KEYCLOAK_ENV_FILE=./infrastructure/keycloak/.env
moodle=infrastructure/moodle
envfile="$moodle/.env"
if [[ ${1:-} == config ]]; then
    KEYCLOAK_ENV_FILE+=.example
    envfile+=.example
fi
auth=(docker compose -p k6-sso-auth --env-file "$KEYCLOAK_ENV_FILE" -f docker-compose.yml -f infrastructure/keycloak/docker-compose.sso.yml)
lms=(docker compose -p k6-sso-lms --env-file "$envfile" -f "$moodle/docker-compose.yml" -f "$moodle/docker-compose.sso.yml")
case "${1:-}" in
config)
    "${auth[@]}" config --quiet
    "${lms[@]}" config --quiet
    ;;
up)
    [[ -f "$envfile" ]] || bash "$moodle/manage.sh" configure
    python3 infrastructure/keycloak/scripts/render_realm.py prepare-sso
    "${auth[@]}" up -d --build --wait --wait-timeout 600
    "${lms[@]}" build moodle gateway
    "${lms[@]}" up -d --no-build --wait --wait-timeout 600
    "${lms[@]}" exec -T --user www-data moodle php /opt/lab.php
    "${lms[@]}" exec -T --user www-data moodle php /var/www/html/admin/cli/purge_caches.php
    python3 -c 'from scripts.verification.verify_moodle_sso import verify_entry_points; verify_entry_points()'
    echo "Moodle $MOODLE_URL • Keycloak UMA + OPA + Cedar"
    ;;
test)
    "${lms[@]}" exec -T --user www-data moodle php /opt/lab.php --check
    python3 scripts/verification/verify_moodle_sso.py
    ;;
benchmark)
    shift
    python3 scripts/verification/benchmark_engines.py --moodle-sso --export-evidence "$@"
    ;;
status)
    "${auth[@]}" ps -a
    "${lms[@]}" ps -a
    ;;
down)
    "${lms[@]}" down
    "${auth[@]}" down
    ;;
*)
    echo 'Usage: bash scripts/moodle-sso.sh {config|up|test|benchmark|status|down}' >&2; exit 2
    ;;
esac
