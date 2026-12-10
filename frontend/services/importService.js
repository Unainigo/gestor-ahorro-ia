import apiClient from "./apiClient.js";

export const importService = {
  async importStatement(accountId, file) {
    const formData = new FormData();
    formData.append("file", file);

    const { data } = await apiClient.post(
      "/transactions/import",
      formData,
      { params: { account_id: accountId } },
    );
    return data;
  },
};
