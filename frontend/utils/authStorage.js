// Only the access JWT is persisted under this central storage key.
export const AUTH_TOKEN_STORAGE_KEY = "gestor-ahorro-ia.access-token";

export function readStoredToken() {
  return window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
}

export function storeToken(token) {
  window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken() {
  window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
}
