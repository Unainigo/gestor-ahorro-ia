import apiClient from "./apiClient.js";

export const authService = {
  register(payload) {
    return apiClient.post("/auth/register", payload, { skipAuth: true });
  },

  login(email, password) {
    return apiClient.post(
      "/auth/login",
      { email, password },
      { skipAuth: true, skipAuthRedirect: true },
    );
  },

  getCurrentUser() {
    return apiClient.get("/users/me");
  },
};
