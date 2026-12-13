import apiClient from "./apiClient.js";

export const transactionService = {
  async getTransactions(accountId) {
    const { data } = await apiClient.get(`/transactions/${accountId}`);
    return data;
  },

  async createTransaction(payload) {
    const { data } = await apiClient.post("/transactions", payload);
    return data;
  },

  async updateTransaction(transactionId, payload) {
    const { data } = await apiClient.put(
      `/transactions/${transactionId}`,
      payload,
    );
    return data;
  },

  async correctTransactionCategory(transactionId, categoryId) {
    const { data } = await apiClient.patch(
      `/transactions/${transactionId}/classification`,
      { category_id: categoryId },
    );
    return data;
  },

  deleteTransaction(transactionId) {
    return apiClient.delete(`/transactions/${transactionId}`);
  },
};
