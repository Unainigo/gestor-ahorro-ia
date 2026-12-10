import axios from "axios";

import {
  clearStoredToken,
  readStoredToken,
} from "../utils/authStorage.js";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

let unauthorizedHandler = null;

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
  return () => {
    if (unauthorizedHandler === handler) unauthorizedHandler = null;
  };
}

apiClient.interceptors.request.use((config) => {
  const token = readStoredToken();
  if (token && !config.skipAuth) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = error.config?.url || "";
    const isLoginRequest = requestUrl.endsWith("/auth/login");
    if (
      error.response?.status === 401 &&
      !error.config?.skipAuthRedirect &&
      !isLoginRequest
    ) {
      clearStoredToken();
      unauthorizedHandler?.();
    }
    return Promise.reject(error);
  },
);

export default apiClient;
