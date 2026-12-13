import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import Transactions from "./Transactions.jsx";
import { accountService } from "../services/accountService.js";
import { categoryService } from "../services/categoryService.js";
import { importService } from "../services/importService.js";
import { transactionService } from "../services/transactionService.js";

vi.mock("../services/accountService.js", () => ({
  accountService: {
    getAccounts: vi.fn(),
  },
}));
vi.mock("../services/categoryService.js", () => ({
  categoryService: {
    getCategories: vi.fn(),
  },
}));
vi.mock("../services/importService.js", () => ({
  importService: {
    importStatement: vi.fn(),
  },
}));
vi.mock("../services/transactionService.js", () => ({
  transactionService: {
    getTransactions: vi.fn(),
    createTransaction: vi.fn(),
    updateTransaction: vi.fn(),
    correctTransactionCategory: vi.fn(),
    deleteTransaction: vi.fn(),
  },
}));

const ACCOUNT = {
  id: "account-private-id",
  name: "Cuenta principal",
  bank_name: "Banco Uno",
  currency: "EUR",
  current_balance: "500.00",
  is_active: true,
};
const SECOND_ACCOUNT = {
  ...ACCOUNT,
  id: "account-secondary-id",
  name: "Cuenta secundaria",
  current_balance: "120.00",
};
const CATEGORY = {
  id: "category-private-id",
  name: "Alimentación",
  training_label: "supermarket",
};
const SECOND_CATEGORY = {
  id: "category-leisure-id",
  name: "Ocio",
  training_label: "leisure",
};
const MANUAL_TRANSACTION = {
  id: "manual-private-id",
  account_id: ACCOUNT.id,
  transaction_date: "2026-03-10",
  description: "Compra local",
  amount: "20.00",
  currency: "EUR",
  is_income: false,
  notes: null,
  category_id: CATEGORY.id,
  external_transaction_id: null,
  classifications: [
    {
      created_at: "2026-03-10T12:00:00Z",
      review_status: "NOT_REQUIRED",
      classification_source: "RULE_ENGINE",
      confidence_score: 97,
    },
  ],
};
const IMPORTED_TRANSACTION = {
  ...MANUAL_TRANSACTION,
  id: "imported-private-id",
  transaction_date: "2026-03-12",
  description: "Compra importada",
  amount: "8.50",
  notes: "Nota existente",
  external_transaction_id: "external-private-id",
  classifications: [
    {
      created_at: "2026-03-12T12:00:00Z",
      review_status: "PENDING_REVIEW",
      classification_source: "ML_MODEL",
      confidence_score: 72,
      model_id: "model-private-id",
    },
  ],
};

function renderTransactions(path = `/transactions/${ACCOUNT.id}`) {
  return render(
    <MemoryRouter
      initialEntries={[path]}
      future={{
        v7_startTransition: true,
        v7_relativeSplatPath: true,
      }}
    >
      <Routes>
        <Route path="/transactions" element={<Transactions />} />
        <Route path="/transactions/:accountId" element={<Transactions />} />
      </Routes>
    </MemoryRouter>,
  );
}

function createDeferred() {
  let resolve;
  let reject;
  const promise = new Promise((resolvePromise, rejectPromise) => {
    resolve = resolvePromise;
    reject = rejectPromise;
  });
  return { promise, resolve, reject };
}

async function startPendingImport(user, deferred, fileName = "extracto.csv") {
  await user.click(await screen.findByText("Importar extracto"));
  const file = new File(["csv contents"], fileName, { type: "text/csv" });
  await user.upload(screen.getByLabelText("Seleccionar archivo"), file);
  importService.importStatement.mockReturnValue(deferred.promise);
  await user.click(screen.getByRole("button", { name: "Importar movimientos" }));
  await screen.findByRole("button", { name: "Importando movimientos…" });
  return file;
}

describe("Transactions page", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    accountService.getAccounts.mockResolvedValue([ACCOUNT]);
    categoryService.getCategories.mockResolvedValue([CATEGORY, SECOND_CATEGORY]);
    transactionService.getTransactions.mockResolvedValue([
      MANUAL_TRANSACTION,
      IMPORTED_TRANSACTION,
    ]);
    transactionService.createTransaction.mockResolvedValue({});
    transactionService.updateTransaction.mockResolvedValue({});
    transactionService.correctTransactionCategory.mockResolvedValue({});
    transactionService.deleteTransaction.mockResolvedValue({});
    importService.importStatement.mockResolvedValue({
      total_rows: 4,
      imported_rows: 3,
      failed_rows: 1,
      message: "Backend technical response",
    });
  });

  it("shows categorized movements and a friendly review notice only", async () => {
    renderTransactions();

    expect(await screen.findByText("Compra importada")).toBeInTheDocument();
    expect(screen.getAllByText("Alimentación")).toHaveLength(2);
    expect(
      screen.getByText("Clasificación pendiente de revisión"),
    ).toBeInTheDocument();
    expect(screen.getByText("Importado")).toBeInTheDocument();
    expect(screen.getByText("Manual")).toBeInTheDocument();
    for (const technicalValue of [
      "supermarket",
      "RULE_ENGINE",
      "ML_MODEL",
      "97",
      "72",
      "model-private-id",
    ]) {
      expect(screen.queryByText(technicalValue)).not.toBeInTheDocument();
    }
    expect(screen.queryByText(ACCOUNT.id)).not.toBeInTheDocument();
    expect(screen.queryByText(CATEGORY.id)).not.toBeInTheDocument();
  });

  it("creates a manual movement using only allowed fields and account currency", async () => {
    const user = userEvent.setup();
    renderTransactions();

    await user.click(
      await screen.findByRole("button", { name: "Añadir movimiento" }),
    );
    fireEvent.change(screen.getByLabelText("Fecha"), {
      target: { value: "2026-03-20" },
    });
    await user.type(screen.getByLabelText("Descripción"), "Nuevo gasto");
    await user.type(screen.getByLabelText("Importe"), "14.25");
    await user.selectOptions(screen.getByLabelText("Tipo"), "expense");
    await user.type(screen.getByLabelText("Notas (opcional)"), "Prueba");
    await user.click(screen.getByRole("button", { name: "Guardar movimiento" }));

    await waitFor(() => {
      expect(transactionService.createTransaction).toHaveBeenCalledWith({
        account_id: ACCOUNT.id,
        transaction_date: "2026-03-20",
        description: "Nuevo gasto",
        amount: "14.25",
        currency: "EUR",
        is_income: false,
        notes: "Prueba",
      });
    });
    expect(transactionService.getTransactions).toHaveBeenCalledTimes(2);
    expect(accountService.getAccounts).toHaveBeenCalledTimes(2);
  });

  it("updates manual movement fields without exposing category or account fields", async () => {
    const user = userEvent.setup();
    renderTransactions();

    await user.click(await screen.findByRole("button", { name: "Editar" }));
    await user.clear(screen.getByLabelText("Descripción"));
    await user.type(screen.getByLabelText("Descripción"), "Compra corregida");
    await user.clear(screen.getByLabelText("Importe"));
    await user.type(screen.getByLabelText("Importe"), "21.00");
    await user.click(screen.getByRole("button", { name: "Guardar cambios" }));

    await waitFor(() => {
      expect(transactionService.updateTransaction).toHaveBeenCalledWith(
        MANUAL_TRANSACTION.id,
        {
          transaction_date: MANUAL_TRANSACTION.transaction_date,
          description: "Compra corregida",
          amount: "21.00",
          is_income: false,
          notes: null,
        },
      );
    });
    expect(accountService.getAccounts).toHaveBeenCalledTimes(2);
  });

  it("corrects a movement category from the transaction card", async () => {
    const user = userEvent.setup();
    const correctedImported = {
      ...IMPORTED_TRANSACTION,
      category_id: SECOND_CATEGORY.id,
      is_user_verified: true,
      classifications: [
        {
          created_at: "2026-03-12T13:00:00Z",
          review_status: "REVIEWED",
          classification_source: "USER_CORRECTION",
          confidence_score: null,
        },
      ],
    };
    transactionService.getTransactions
      .mockResolvedValueOnce([MANUAL_TRANSACTION, IMPORTED_TRANSACTION])
      .mockResolvedValueOnce([MANUAL_TRANSACTION, correctedImported]);
    renderTransactions();

    const importedCard = (await screen.findByText("Compra importada")).closest(
      "article",
    );
    await user.click(
      within(importedCard).getByRole("button", {
        name: "Cambiar categoría",
      }),
    );
    await user.selectOptions(
      within(importedCard).getByLabelText("Nueva categoría"),
      SECOND_CATEGORY.id,
    );
    await user.click(
      within(importedCard).getByRole("button", {
        name: "Guardar categoría",
      }),
    );

    await waitFor(() => {
      expect(
        transactionService.correctTransactionCategory,
      ).toHaveBeenCalledWith(
        IMPORTED_TRANSACTION.id,
        SECOND_CATEGORY.id,
      );
    });
    expect(await screen.findByText("Ocio")).toBeInTheDocument();
  });

  it("keeps the category unchanged and shows an error when correction fails", async () => {
    const user = userEvent.setup();
    transactionService.correctTransactionCategory.mockRejectedValue(
      new Error("Correction failed"),
    );
    renderTransactions();

    const importedCard = (await screen.findByText("Compra importada")).closest(
      "article",
    );
    await user.click(
      within(importedCard).getByRole("button", {
        name: "Cambiar categoría",
      }),
    );
    await user.selectOptions(
      within(importedCard).getByLabelText("Nueva categoría"),
      SECOND_CATEGORY.id,
    );
    await user.click(
      within(importedCard).getByRole("button", {
        name: "Guardar categoría",
      }),
    );

    expect(
      await screen.findByText(
        "No se pudo corregir la categoría. Inténtalo de nuevo.",
      ),
    ).toBeInTheDocument();
    expect(
      within(importedCard)
        .getByText("Categoría")
        .closest("div")
        ?.querySelector("dd"),
    ).toHaveTextContent("Alimentación");
  });

  it("allows imported movements to update notes only and never offers deletion", async () => {
    const user = userEvent.setup();
    renderTransactions();

    const importedCard = (await screen.findByText("Compra importada")).closest(
      "article",
    );
    await user.click(
      within(importedCard).getByRole("button", { name: "Editar notas" }),
    );
    const notesField = within(importedCard).getByLabelText("Notas");
    await user.clear(notesField);
    await user.type(notesField, "Nota nueva");
    await user.click(
      within(importedCard).getByRole("button", { name: "Guardar cambios" }),
    );

    await waitFor(() => {
      expect(transactionService.updateTransaction).toHaveBeenCalledWith(
        IMPORTED_TRANSACTION.id,
        { notes: "Nota nueva" },
      );
    });
    expect(
      within(importedCard).queryByRole("button", { name: "Eliminar" }),
    ).not.toBeInTheDocument();
  });

  it("requires confirmation before deleting a manual movement", async () => {
    const user = userEvent.setup();
    renderTransactions();

    const manualCard = (await screen.findByText("Compra local")).closest(
      "article",
    );
    await user.click(
      within(manualCard).getByRole("button", { name: "Eliminar" }),
    );
    expect(transactionService.deleteTransaction).not.toHaveBeenCalled();
    await user.click(
      within(manualCard).getByRole("button", {
        name: "Confirmar eliminación",
      }),
    );

    await waitFor(() => {
      expect(transactionService.deleteTransaction).toHaveBeenCalledWith(
        MANUAL_TRANSACTION.id,
      );
    });
  });

  it("blocks deletion if a movement is imported before confirmation", async () => {
    const user = userEvent.setup();
    const movement = { ...MANUAL_TRANSACTION };
    transactionService.getTransactions.mockResolvedValue([
      movement,
      IMPORTED_TRANSACTION,
    ]);
    renderTransactions();

    const manualCard = (await screen.findByText("Compra local")).closest(
      "article",
    );
    await user.click(
      within(manualCard).getByRole("button", { name: "Eliminar" }),
    );
    movement.external_transaction_id = "now-imported";
    await user.click(
      within(manualCard).getByRole("button", {
        name: "Confirmar eliminación",
      }),
    );

    expect(transactionService.deleteTransaction).not.toHaveBeenCalled();
    expect(
      await screen.findByText(
        "Los movimientos importados no pueden eliminarse desde la aplicación.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Confirmar eliminación" }),
    ).not.toBeInTheDocument();
  });

  it("imports a single supported file and presents aggregate results", async () => {
    const user = userEvent.setup();
    renderTransactions();
    await user.click(await screen.findByText("Importar extracto"));

    const file = new File(["csv contents"], "extracto.csv", {
      type: "text/csv",
    });
    await user.upload(screen.getByLabelText("Seleccionar archivo"), file);
    expect(screen.getByText("extracto.csv")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Importar movimientos" }));

    await waitFor(() => {
      expect(importService.importStatement).toHaveBeenCalledWith(
        ACCOUNT.id,
        file,
      );
    });
    expect(await screen.findByText("Filas procesadas")).toBeInTheDocument();
    expect(screen.getByText("Movimientos importados")).toBeInTheDocument();
    expect(screen.getByText("Filas no importadas")).toBeInTheDocument();
    expect(screen.getByText("Errores informados")).toBeInTheDocument();
    expect(
      screen.queryByText("Backend technical response"),
    ).not.toBeInTheDocument();
    expect(transactionService.getTransactions).toHaveBeenCalledTimes(2);
    expect(accountService.getAccounts).toHaveBeenCalledTimes(2);
  });

  it("disables account, file and movement controls while importing and restores them on success", async () => {
    const user = userEvent.setup();
    const deferred = createDeferred();
    accountService.getAccounts.mockResolvedValue([ACCOUNT, SECOND_ACCOUNT]);
    renderTransactions();

    await screen.findByText("Compra local");
    const file = await startPendingImport(user, deferred);
    const fileInput = screen.getByLabelText("Seleccionar archivo");
    const accountSelect = screen.getByLabelText("Cuenta");
    const dropZone = screen.getByRole("group", {
      name: "Zona de selección de archivo",
    });
    const alternativeFile = new File(["other"], "otro.csv", {
      type: "text/csv",
    });

    expect(fileInput).toBeDisabled();
    expect(accountSelect).toBeDisabled();
    expect(screen.getByRole("button", { name: "Añadir movimiento" })).toBeDisabled();
    expect(dropZone).toHaveAttribute("aria-disabled", "true");
    expect(
      screen.getByText(
        "La selección y el arrastre están deshabilitados durante la importación.",
      ),
    ).toHaveAttribute("aria-live", "polite");

    fireEvent.change(fileInput, { target: { files: [alternativeFile] } });
    fireEvent.drop(dropZone, {
      dataTransfer: { files: [alternativeFile] },
    });
    fireEvent.change(accountSelect, {
      target: { value: SECOND_ACCOUNT.id },
    });

    expect(screen.getByText(file.name)).toBeInTheDocument();
    expect(screen.queryByText(alternativeFile.name)).not.toBeInTheDocument();
    expect(accountSelect).toHaveValue(ACCOUNT.id);
    const manualCard = screen.getByText("Compra local").closest("article");
    expect(
      within(manualCard).getByRole("button", { name: "Editar" }),
    ).toBeDisabled();
    expect(
      within(manualCard).getByRole("button", { name: "Eliminar" }),
    ).toBeDisabled();

    await act(async () => {
      deferred.resolve({
        total_rows: 1,
        imported_rows: 1,
        failed_rows: 0,
      });
      await deferred.promise;
    });

    await waitFor(() => {
      expect(fileInput).toBeEnabled();
      expect(accountSelect).toBeEnabled();
      expect(
        screen.getByRole("button", { name: "Añadir movimiento" }),
      ).toBeEnabled();
    });
    expect(dropZone).toHaveAttribute("aria-disabled", "false");
    expect(
      within(manualCard).getByRole("button", { name: "Editar" }),
    ).toBeEnabled();
    expect(
      within(manualCard).getByRole("button", { name: "Eliminar" }),
    ).toBeEnabled();
  });

  it("does not submit create or edit handlers while importing and restores controls after an error", async () => {
    const user = userEvent.setup();
    const deferred = createDeferred();
    renderTransactions();

    await user.click(
      await screen.findByRole("button", { name: "Añadir movimiento" }),
    );
    const createForm = document.querySelector(".movement-form");
    const manualCard = screen.getByText("Compra local").closest("article");
    await user.click(within(manualCard).getByRole("button", { name: "Editar" }));
    await startPendingImport(user, deferred);

    fireEvent.submit(createForm);
    fireEvent.submit(manualCard.querySelector(".transaction-edit"));

    expect(transactionService.createTransaction).not.toHaveBeenCalled();
    expect(transactionService.updateTransaction).not.toHaveBeenCalled();

    await act(async () => {
      deferred.reject(new Error("Import failed"));
      await deferred.promise.catch(() => {});
    });

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "Cerrar formulario" }),
      ).toBeEnabled();
      expect(within(createForm).getByLabelText("Descripción")).toBeEnabled();
      expect(
        within(manualCard).getByRole("button", { name: "Guardar cambios" }),
      ).toBeEnabled();
    });
    expect(screen.getByRole("alert")).toHaveTextContent(
      "No se ha podido importar el extracto.",
    );
    expect(transactionService.createTransaction).not.toHaveBeenCalled();
    expect(transactionService.updateTransaction).not.toHaveBeenCalled();
  });

  it("does not delete a movement while importing", async () => {
    const user = userEvent.setup();
    const deferred = createDeferred();
    renderTransactions();

    const manualCard = (await screen.findByText("Compra local")).closest(
      "article",
    );
    await user.click(
      within(manualCard).getByRole("button", { name: "Eliminar" }),
    );
    await startPendingImport(user, deferred);

    const confirmButton = within(manualCard).getByRole("button", {
      name: "Confirmar eliminación",
    });
    expect(confirmButton).toBeDisabled();
    fireEvent.click(confirmButton);
    expect(transactionService.deleteTransaction).not.toHaveBeenCalled();

    await act(async () => {
      deferred.reject(new Error("Import failed"));
      await deferred.promise.catch(() => {});
    });
    await waitFor(() => expect(confirmButton).toBeEnabled());
    expect(transactionService.deleteTransaction).not.toHaveBeenCalled();
  });

  it("rejects unsupported extensions and multiple dropped files", async () => {
    const user = userEvent.setup();
    renderTransactions();
    await user.click(await screen.findByText("Importar extracto"));

    const fileInput = screen.getByLabelText("Seleccionar archivo");
    fireEvent.change(fileInput, {
      target: {
        files: [new File(["bad"], "extracto.pdf", { type: "application/pdf" })],
      },
    });
    expect(
      screen.getByText("Formato no compatible. Utiliza CSV, XLS o XLSX."),
    ).toBeInTheDocument();

    const dropZone = screen
      .getByText("Arrastra aquí un archivo CSV, XLS o XLSX.")
      .closest(".drop-zone");
    fireEvent.dragEnter(dropZone, { dataTransfer: { files: [] } });
    fireEvent.drop(dropZone, {
      dataTransfer: {
        files: [
          new File(["one"], "uno.csv"),
          new File(["two"], "dos.csv"),
        ],
      },
    });
    expect(screen.getByText("Selecciona un único archivo.")).toBeInTheDocument();
  });

  it("does not allow creation or import destinations to use inactive accounts", async () => {
    const user = userEvent.setup();
    accountService.getAccounts.mockResolvedValue([
      { ...ACCOUNT, is_active: false },
    ]);
    renderTransactions();

    expect(
      await screen.findByText(/Esta cuenta está inactiva/),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Añadir movimiento" }),
    ).not.toBeInTheDocument();
    await user.click(await screen.findByText("Importar extracto"));
    expect(
      screen.getByText("Selecciona una cuenta activa para importar un extracto."),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText("Seleccionar archivo")).not.toBeInTheDocument();
  });
});
