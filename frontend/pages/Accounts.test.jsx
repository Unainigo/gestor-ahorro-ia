import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import Accounts from "./Accounts.jsx";
import { accountService } from "../services/accountService.js";

vi.mock("../services/accountService.js", () => ({
  accountService: {
    getAccounts: vi.fn(),
    createAccount: vi.fn(),
    updateAccount: vi.fn(),
    deleteAccount: vi.fn(),
  },
}));

const ACCOUNT = {
  id: "account-private-id",
  user_id: "user-private-id",
  name: "Cuenta principal",
  bank_name: "Banco Uno",
  account_type: "checking",
  currency: "EUR",
  current_balance: "1234.50",
  is_active: true,
};

function renderAccounts() {
  return render(
    <MemoryRouter
      future={{
        v7_startTransition: true,
        v7_relativeSplatPath: true,
      }}
    >
      <Accounts />
    </MemoryRouter>,
  );
}

describe("Accounts page", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    accountService.getAccounts.mockResolvedValue([ACCOUNT]);
    accountService.createAccount.mockResolvedValue(ACCOUNT);
    accountService.updateAccount.mockResolvedValue(ACCOUNT);
    accountService.deleteAccount.mockResolvedValue({});
  });

  it("shows account details without exposing identifiers", async () => {
    renderAccounts();

    expect(
      await screen.findByRole("heading", { name: "Cuenta principal" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Cuenta corriente")).toBeInTheDocument();
    expect(screen.getByText("Banco Uno")).toBeInTheDocument();
    expect(screen.getByText(/Saldo actual calculado/)).toBeInTheDocument();
    expect(screen.queryByText(ACCOUNT.id)).not.toBeInTheDocument();
    expect(screen.queryByText(ACCOUNT.user_id)).not.toBeInTheDocument();
  });

  it("creates a checking account with a zero initial balance", async () => {
    const user = userEvent.setup();
    accountService.getAccounts
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([ACCOUNT]);
    renderAccounts();

    await user.click(await screen.findByRole("button", { name: "Crear cuenta" }));
    await user.type(screen.getByLabelText("Nombre de la cuenta"), "Ahorro");
    await user.type(screen.getByLabelText("Banco"), "Banco Dos");
    await user.clear(screen.getByLabelText("Saldo inicial"));
    await user.type(screen.getByLabelText("Saldo inicial"), "0");
    await user.click(screen.getByRole("button", { name: "Guardar cuenta" }));

    await waitFor(() => {
      expect(accountService.createAccount).toHaveBeenCalledWith({
        name: "Ahorro",
        bank_name: "Banco Dos",
        account_type: "checking",
        currency: "EUR",
        current_balance: "0",
      });
    });
    expect(
      await screen.findByRole("status"),
    ).toHaveTextContent("Cuenta creada correctamente.");
  });

  it("updates the account name without sending read-only fields", async () => {
    const user = userEvent.setup();
    renderAccounts();

    await user.click(
      await screen.findByRole("button", { name: "Editar nombre" }),
    );
    const nameField = screen.getByLabelText("Nombre de la cuenta");
    await user.clear(nameField);
    await user.type(nameField, "Cuenta renombrada");
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => {
      expect(accountService.updateAccount).toHaveBeenCalledWith(
        ACCOUNT.id,
        { name: "Cuenta renombrada" },
      );
    });
  });

  it("changes active status with only the is_active field", async () => {
    const user = userEvent.setup();
    renderAccounts();

    await user.click(await screen.findByRole("button", { name: "Desactivar" }));

    await waitFor(() => {
      expect(accountService.updateAccount).toHaveBeenCalledWith(
        ACCOUNT.id,
        { is_active: false },
      );
    });
  });

  it("requires explicit confirmation before soft deleting an account", async () => {
    const user = userEvent.setup();
    renderAccounts();

    await user.click(await screen.findByRole("button", { name: "Eliminar" }));
    expect(
      screen.getByText(/no elimina físicamente el histórico almacenado/i),
    ).toBeInTheDocument();
    expect(accountService.deleteAccount).not.toHaveBeenCalled();

    await user.click(
      screen.getByRole("button", { name: "Confirmar eliminación" }),
    );
    await waitFor(() => {
      expect(accountService.deleteAccount).toHaveBeenCalledWith(ACCOUNT.id);
    });
    expect(
      await screen.findByRole("status"),
    ).toHaveTextContent("Cuenta eliminada correctamente.");
  });

  it("shows a friendly message when accounts cannot be loaded", async () => {
    accountService.getAccounts.mockRejectedValue({
      response: { status: 500, data: { detail: "internal traceback" } },
    });
    renderAccounts();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No se pudieron cargar las cuentas. Inténtalo de nuevo.",
    );
    expect(screen.queryByText(/internal traceback/i)).not.toBeInTheDocument();
  });
});
