import { getAppConfig, keycloak } from '../auth/keycloak';

export class ApiError extends Error {
  constructor(status, message, data = null) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

export async function apiRequest(path, { method = 'GET', body = null, engine = null, headers = {}, onUnauthorized = null } = {}) {
  if (keycloak.authenticated) {
    try {
      await keycloak.updateToken(30);
    } catch {
      if (onUnauthorized) onUnauthorized();
      throw new ApiError(401, 'Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.');
    }
  }

  const reqHeaders = {
    ...headers,
  };

  if (keycloak.token) {
    reqHeaders['Authorization'] = `Bearer ${keycloak.token}`;
  }

  const { labMode } = getAppConfig();
  if (labMode && engine && ['opa', 'cedar', 'keycloak'].includes(engine)) {
    reqHeaders['X-Auth-Engine'] = engine;
  }

  const options = {
    method,
    headers: reqHeaders,
  };

  if (body !== null) {
    reqHeaders['Content-Type'] = 'application/json';
    options.body = JSON.stringify(body);
  }

  const resp = await fetch(path, options);
  const text = await resp.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (resp.status === 401) {
    if (onUnauthorized) onUnauthorized();
    throw new ApiError(401, data?.detail || 'Chưa xác thực hoặc token không hợp lệ (401).', data);
  }

  if (resp.status === 403) {
    const reason = data?.reason || data?.detail || 'Truy cập bị từ chối (403).';
    throw new ApiError(403, reason, data);
  }

  if (!resp.ok) {
    throw new ApiError(resp.status, data?.detail || `Lỗi hệ thống (${resp.status}).`, data);
  }

  return data;
}
