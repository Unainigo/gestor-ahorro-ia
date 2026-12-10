import { beforeEach, describe, expect, it, vi } from "vitest";

import apiClient from "./apiClient.js";
import { accountService } from "./accountService.js";
import { categoryService } from "./categoryService.js";
import { importService } from "./importService.js";
import { transactionService } from "./transactionService.js";

vi.mock("./apiClient.js", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe("F02 API services", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    apiClient.get.mockResolvedValue({ data: [] });
    apiClient.post.mockResolvedValue({ data: {} });
    apiClient.put.mockResolvedValue({ data: {} });
    apiClient.delete.mockResolvedValue({ data: {} });
  });

  it("uses the established account, transaction, and category endpoints", async () => {
    await accountService.getAccounts();
    await accountService.createAccount({ name: "Cuenta" });
    await accountService.updateAccount("account-id", { is_active: false });
    await accountService.deleteAccount("account-id");
    await transactionService.getTransactions("account-id");
    await transactionService.createTransaction({ description: "Compra" });
    await transactionService.updateTransaction("transaction-id", {
      notes: null,
    });
    await transactionService.deleteTransaction("transaction-id");
    await categoryService.getCategories();

    expect(apiClient.get).toHaveBeenNthCalledWith(1, "/accounts");
    expect(apiClient.post).toHaveBeenCalledWith("/accounts", {
      name: "Cuenta",
    });
    expect(apiClient.put).toHaveBeenCalledWith("/accounts/account-id", {
      is_active: false,
    });
    expect(apiClient.delete).toHaveBeenCalledWith("/accounts/account-id");
    expect(apiClient.get).toHaveBeenNthCalledWith(
      2,
      "/transactions/account-id",
    );
    expect(apiClient.post).toHaveBeenCalledWith("/transactions", {
      description: "Compra",
    });
    expect(apiClient.put).toHaveBeenCalledWith(
      "/transactions/transaction-id",
      { notes: null },
    );
    expect(apiClient.delete).toHaveBeenCalledWith(
      "/transactions/transaction-id",
    );
    expect(apiClient.get).toHaveBeenNthCalledWith(3, "/categories");
  });

  it("sends a multipart file and account query parameter without setting content type", async () => {
    const file = new File(["csv"], "extracto.csv", { type: "text/csv" });

    await importService.importStatement("account-id", file);

    const [url, formData, config] = apiClient.post.mock.calls[0];
    expect(url).toBe("/transactions/import");
    expect(Array.from(formData.keys())).toEqual(["file"]);
    expect(formData.get("file")).toBe(file);
    expect(config).toEqual({ params: { account_id: "account-id" } });
    expect(config.headers).toBeUndefined();
  });
});
