import apiClient from "./apiClient.js";

export const accountService = {
  async getAccounts() {
    const { data } = await apiClient.get("/accounts");
    return data;
  },

  async createAccount(payload) {
    const { data } = await apiClient.post("/accounts", payload);
    return data;
  },

  async updateAccount(accountId, payload) {
    const { data } = await apiClient.put(`/accounts/${accountId}`, payload);
    return data;
  },

  deleteAccount(accountId) {
    return apiClient.delete(`/accounts/${accountId}`);
  },
};
