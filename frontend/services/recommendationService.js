import apiClient from "./apiClient.js";

export const recommendationService = {
  async getRecommendations() {
    const { data } = await apiClient.get("/recommendations");
    return data;
  },
};
