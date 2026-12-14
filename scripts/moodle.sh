#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
MOODLE_DIR="$ROOT_DIR/moodle"
ENV_FILE="$MOODLE_DIR/.env"

case "${1:-}" in
  configure)
    exec bash "$MOODLE_DIR/manage.sh" configure
    ;;
  config)
    [[ -f "$ENV_FILE" ]] || ENV_FILE="$MOODLE_DIR/.env.example"
    exec docker compose --env-file "$ENV_FILE" -f "$MOODLE_DIR/docker-compose.yml" -f "$MOODLE_DIR/docker-compose.dacn.yml" config --quiet
    ;;
  up|seed|down|ps|logs)
    [[ -f "$ENV_FILE" ]] || { echo "Run first: bash scripts/moodle.sh configure" >&2; exit 1; }
    dc=(docker compose --env-file "$ENV_FILE" -f "$MOODLE_DIR/docker-compose.yml" -f "$MOODLE_DIR/docker-compose.dacn.yml")
    case "$1" in
      up)   exec "${dc[@]}" up -d --build ;;
      seed) "${dc[@]}" exec -T --user www-data moodle php /opt/lab.php && exec "${dc[@]}" exec -T --user www-data moodle php /var/www/html/admin/cli/purge_caches.php ;;
      down) exec "${dc[@]}" down ;;
      ps)   exec "${dc[@]}" ps -a ;;
      logs) exec "${dc[@]}" logs --tail=100 ;;
    esac
    ;;
  *)
    echo "Usage: bash scripts/moodle.sh {configure|config|up|seed|down|ps|logs}" >&2
    exit 2
    ;;
esac
