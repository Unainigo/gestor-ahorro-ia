import apiClient from "./apiClient.js";

export const forecastService = {
  async getForecast(accountId) {
    const { data } = await apiClient.get("/predictions/forecast", {
      params: { account_id: accountId },
    });
    return data;
  },
};
