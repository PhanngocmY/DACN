import Keycloak from 'keycloak-js';

export function getAppConfig() {
  const cfg = window.__APP_CONFIG__ || {};
  return {
    keycloakUrl: cfg.KEYCLOAK_PUBLIC_URL || 'http://localhost:8080',
    realm: cfg.KEYCLOAK_REALM || 'k6-lab',
    clientId: cfg.KEYCLOAK_FE_CLIENT_ID || 'k6-demo-app',
    labMode: cfg.LAB_MODE !== undefined ? Boolean(cfg.LAB_MODE) : true,
  };
}

const config = getAppConfig();

export const keycloak = new Keycloak({
  url: config.keycloakUrl,
  realm: config.realm,
  clientId: config.clientId,
});

let initPromise = null;

export function initKeycloak() {
  if (!initPromise) {
    initPromise = keycloak.init({
      onLoad: 'check-sso',
      pkceMethod: 'S256',
      checkLoginIframe: false,
    });
  }
  return initPromise;
}
