#!/bin/sh
set -e

cat <<EOF > /usr/share/nginx/html/env-config.js
window.__APP_CONFIG__ = {
  KEYCLOAK_PUBLIC_URL: "${KEYCLOAK_PUBLIC_URL:-http://localhost:8080}",
  KEYCLOAK_REALM: "${KEYCLOAK_REALM:-k6-lab}",
  KEYCLOAK_FE_CLIENT_ID: "${KEYCLOAK_FE_CLIENT_ID:-k6-demo-app}",
  LAB_MODE: ${LAB_MODE:-true}
};
EOF

exec nginx -g "daemon off;"
