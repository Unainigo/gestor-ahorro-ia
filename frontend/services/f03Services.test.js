import { beforeEach, describe, expect, it, vi } from "vitest";

import apiClient from "./apiClient.js";
import { forecastService } from "./forecastService.js";
import { recommendationService } from "./recommendationService.js";

vi.mock("./apiClient.js", () => ({
  default: { get: vi.fn() },
}));

describe("F03 services", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("requests a forecast with the account id in query params", async () => {
    const response = { account_id: "private-account-id" };
    apiClient.get.mockResolvedValue({ data: response });

    await expect(
      forecastService.getForecast("private-account-id"),
    ).resolves.toEqual(response);
    expect(apiClient.get).toHaveBeenCalledWith("/predictions/forecast", {
      params: { account_id: "private-account-id" },
    });
  });

  it("requests recommendations without user or account parameters", async () => {
    const response = { currency_groups: [] };
    apiClient.get.mockResolvedValue({ data: response });

    await expect(recommendationService.getRecommendations()).resolves.toEqual(
      response,
    );
    expect(apiClient.get).toHaveBeenCalledWith("/recommendations");
    expect(apiClient.get.mock.calls[0]).toHaveLength(1);
  });
});
