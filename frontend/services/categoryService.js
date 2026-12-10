import apiClient from "./apiClient.js";

export const categoryService = {
  async getCategories() {
    const { data } = await apiClient.get("/categories");
    return data;
  },
};
