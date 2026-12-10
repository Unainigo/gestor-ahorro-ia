import { afterEach, describe, expect, it, vi } from "vitest";
import { AxiosError } from "axios";

import apiClient, { setUnauthorizedHandler } from "./apiClient.js";
import { AUTH_TOKEN_STORAGE_KEY } from "../utils/authStorage.js";

const originalAdapter = apiClient.defaults.adapter;

function unauthorizedAdapter(config) {
  const response = {
    data: { detail: "Unauthorized" },
    status: 401,
    statusText: "Unauthorized",
    headers: {},
    config,
  };
  return Promise.reject(
    new AxiosError("Unauthorized", "ERR_BAD_REQUEST", config, {}, response),
  );
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  setUnauthorizedHandler(null);
  window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
});

describe("central API client", () => {
  it("automatically serializes authentication, account, and movement JSON requests", async () => {
    const adapter = vi.fn(async (config) => ({
      data: {},
      status: 200,
      statusText: "OK",
      headers: {},
      config,
    }));
    apiClient.defaults.adapter = adapter;

    await apiClient.post(
      "/auth/login",
      { email: "user@example.com", password: "secret" },
      { skipAuth: true, skipAuthRedirect: true },
    );
    await apiClient.post("/accounts", { name: "Cuenta" });
    await apiClient.post("/transactions", { description: "Compra" });

    expect(apiClient.defaults.headers.common["Content-Type"]).toBeUndefined();
    expect(adapter).toHaveBeenCalledTimes(3);
    for (const [config] of adapter.mock.calls) {
      expect(config.headers.get("Content-Type")).toMatch(
        /application\/json/i,
      );
      expect(typeof config.data).toBe("string");
    }
  });

  it("does not force a content type for FormData requests", async () => {
    const adapter = vi.fn(async (config) => ({
      data: {},
      status: 200,
      statusText: "OK",
      headers: {},
      config,
    }));
    apiClient.defaults.adapter = adapter;
    const formData = new FormData();
    formData.append("file", new File(["csv"], "extracto.csv"));

    await apiClient.post(
      "/transactions/import",
      formData,
      { params: { account_id: "account-id" } },
    );

    const [config] = adapter.mock.calls[0];
    expect(config.data).toBe(formData);
    expect(config.params).toEqual({ account_id: "account-id" });
    expect(config.headers.get("Content-Type")).not.toMatch(
      /application\/json/i,
    );
    expect(apiClient.defaults.headers.common["Content-Type"]).toBeUndefined();
    expect(apiClient.defaults.headers.post["Content-Type"]).toBeUndefined();
  });

  it("adds the stored bearer token to requests", async () => {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "jwt-for-test");
    const adapter = vi.fn(async (config) => ({
      data: {},
      status: 200,
      statusText: "OK",
      headers: {},
      config,
    }));
    apiClient.defaults.adapter = adapter;

    await apiClient.get("/users/me");

    expect(adapter.mock.calls[0][0].headers.Authorization).toBe(
      "Bearer jwt-for-test",
    );
  });

  it("clears and notifies the auth system on a protected 401", async () => {
    const onUnauthorized = vi.fn();
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "expired-jwt");
    setUnauthorizedHandler(onUnauthorized);
    apiClient.defaults.adapter = unauthorizedAdapter;

    await expect(apiClient.get("/users/me")).rejects.toMatchObject({
      response: { status: 401 },
    });

    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBeNull();
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("does not redirect or clear the session for a login 401", async () => {
    const onUnauthorized = vi.fn();
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, "existing-jwt");
    setUnauthorizedHandler(onUnauthorized);
    apiClient.defaults.adapter = unauthorizedAdapter;

    await expect(
      apiClient.post(
        "/auth/login",
        { email: "user@example.com", password: "incorrect" },
        { skipAuth: true, skipAuthRedirect: true },
      ),
    ).rejects.toMatchObject({ response: { status: 401 } });

    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBe(
      "existing-jwt",
    );
    expect(onUnauthorized).not.toHaveBeenCalled();
  });
});
