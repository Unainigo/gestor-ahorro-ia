import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import Forecast from "./Forecast.jsx";
import { accountService } from "../services/accountService.js";
import { forecastService } from "../services/forecastService.js";

vi.mock("../services/accountService.js", () => ({
  accountService: { getAccounts: vi.fn() },
}));
vi.mock("../services/forecastService.js", () => ({
  forecastService: { getForecast: vi.fn() },
}));
vi.mock("recharts", () => ({
  CartesianGrid: () => null,
  Line: ({ name }) => <span>{name}</span>,
  LineChart: ({ data, children }) => (
    <div data-testid="forecast-chart-data" data-count={data.length}>{children}</div>
  ),
  ResponsiveContainer: ({ children }) => <div>{children}</div>,
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
}));

const ACCOUNT = {
  id: "private-account-id",
  name: "Cuenta principal",
  bank_name: "Banco Uno",
  currency: "EUR",
  is_active: true,
};
const SECOND_ACCOUNT = {
  id: "private-account-id-2",
  name: "Cuenta secundaria",
  bank_name: "Banco Dos",
  currency: "USD",
  is_active: true,
};
const MONTHS = Array.from({ length: 12 }, (_, index) => {
  const month = String(index + 1).padStart(2, "0");
  return {
    month: `2026-${month}`,
    forecast_income: 100 + index,
    forecast_expenses: 50 + index,
    forecast_net_cashflow: 50,
    projected_balance: 1000 + index * 50,
  };
});

function forecastFor(account = ACCOUNT) {
  return {
    account_id: account.id,
    account_name: account.name,
    currency: account.currency,
    current_balance: 5000,
    method: "seasonal_naive_monthly",
    history: {
      from_month: "2024-01",
      through_month: "2025-12",
      months: 24,
    },
    monthly_forecasts: MONTHS,
    horizon_summary: [3, 6, 12].map((horizon_months) => ({
      horizon_months,
      forecast_income: 300 * horizon_months,
      forecast_expenses: 100 * horizon_months,
      forecast_net_cashflow: 200 * horizon_months,
      projected_balance: 5000 + 200 * horizon_months,
    })),
  };
}

function renderPage(state = undefined) {
  return render(
    <MemoryRouter
      initialEntries={[
        state
          ? { pathname: "/forecast", state }
          : "/forecast",
      ]}
    >
      <Forecast />
    </MemoryRouter>,
  );
}

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((resolvePromise, rejectPromise) => {
    resolve = resolvePromise;
    reject = rejectPromise;
  });
  return { promise, resolve, reject };
}

describe("Forecast page", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    accountService.getAccounts.mockResolvedValue([
      ACCOUNT,
      SECOND_ACCOUNT,
      { ...ACCOUNT, id: "inactive-id", is_active: false },
    ]);
    forecastService.getForecast.mockImplementation(async (accountId) =>
      forecastFor(accountId === SECOND_ACCOUNT.id ? SECOND_ACCOUNT : ACCOUNT),
    );
  });

  it("uses only active accounts, selects one automatically and never displays UUIDs", async () => {
    renderPage();

    expect(await screen.findByRole("heading", { name: "Cuenta principal" })).toBeInTheDocument();
    expect(forecastService.getForecast).toHaveBeenCalledWith(ACCOUNT.id);
    expect(screen.getByRole("option", { name: "Cuenta principal · Banco Uno · EUR" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "Cuenta secundaria · Banco Dos · USD" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: /inactive-id/ })).not.toBeInTheDocument();
    expect(screen.queryByText(ACCOUNT.id)).not.toBeInTheDocument();
  });

  it("respects a valid account passed through navigation state", async () => {
    renderPage({ accountId: SECOND_ACCOUNT.id });

    expect(await screen.findByRole("heading", { name: "Cuenta secundaria" })).toBeInTheDocument();
    expect(forecastService.getForecast).toHaveBeenCalledTimes(1);
    expect(forecastService.getForecast).toHaveBeenCalledWith(SECOND_ACCOUNT.id);
  });

  it("automatically requests a new forecast when the account changes", async () => {
    renderPage();
    await screen.findByRole("heading", { name: "Cuenta principal" });

    fireEvent.change(screen.getByLabelText("Cuenta"), {
      target: { value: SECOND_ACCOUNT.id },
    });

    expect(await screen.findByRole("heading", { name: "Cuenta secundaria" })).toBeInTheDocument();
    expect(forecastService.getForecast).toHaveBeenCalledWith(SECOND_ACCOUNT.id);
  });

  it("does not allow a late response from the previous account to replace the current forecast", async () => {
    const first = deferred();
    const second = deferred();
    forecastService.getForecast
      .mockReturnValueOnce(first.promise)
      .mockReturnValueOnce(second.promise);
    renderPage();

    await waitFor(() =>
      expect(forecastService.getForecast).toHaveBeenCalledWith(ACCOUNT.id),
    );
    fireEvent.change(screen.getByLabelText("Cuenta"), {
      target: { value: SECOND_ACCOUNT.id },
    });
    await waitFor(() =>
      expect(forecastService.getForecast).toHaveBeenCalledWith(SECOND_ACCOUNT.id),
    );

    await act(async () => {
      second.resolve(forecastFor(SECOND_ACCOUNT));
      await second.promise;
    });
    expect(await screen.findByRole("heading", { name: "Cuenta secundaria" })).toBeInTheDocument();

    await act(async () => {
      first.resolve(forecastFor(ACCOUNT));
      await first.promise;
    });
    expect(screen.getByRole("heading", { name: "Cuenta secundaria" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Cuenta principal" })).not.toBeInTheDocument();
  });

  it("shows account history, all horizons, chart, monthly table and the forecast disclaimer", async () => {
    renderPage();

    expect(await screen.findByText("Saldo actual calculado")).toBeInTheDocument();
    expect(screen.getByText(/^5000,00\s+€$/)).toBeInTheDocument();
    expect(screen.getByText("enero de 2024 – diciembre de 2025")).toBeInTheDocument();
    expect(screen.getByText("24", { exact: true })).toBeInTheDocument();
    for (const horizon of ["3 meses", "6 meses", "12 meses"]) {
      expect(screen.getByRole("heading", { name: horizon })).toBeInTheDocument();
    }
    expect(screen.getByTestId("forecast-chart-data")).toHaveAttribute("data-count", "12");
    expect(
      within(screen.getByRole("list", { name: "Series del gráfico" })).getByText(
        "Saldo proyectado",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(within(screen.getByRole("table")).getAllByRole("row")).toHaveLength(13);
    expect(screen.getByText(/no garantizan resultados futuros/)).toBeInTheDocument();
    expect(screen.queryByText("seasonal_naive_monthly")).not.toBeInTheDocument();
  });

  it("shows a friendly 422 message and leaves the account selector available", async () => {
    forecastService.getForecast.mockRejectedValue({
      response: { status: 422, data: { detail: "technical detail" } },
    });
    renderPage();

    expect(
      await screen.findByText(
        "Todavía no podemos generar una previsión para esta cuenta.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Se necesitan al menos 24 meses completos de movimientos para realizar una estimación fiable.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Cuenta")).toBeEnabled();
    expect(screen.queryByText("technical detail")).not.toBeInTheDocument();
  });

  it("shows a neutral 404 message, clears selection and refreshes accounts", async () => {
    accountService.getAccounts
      .mockResolvedValueOnce([ACCOUNT, SECOND_ACCOUNT])
      .mockResolvedValueOnce([SECOND_ACCOUNT]);
    forecastService.getForecast.mockRejectedValue({
      response: { status: 404 },
    });
    renderPage();

    expect(
      await screen.findByText("La cuenta seleccionada ya no está disponible."),
    ).toBeInTheDocument();
    await waitFor(() => expect(accountService.getAccounts).toHaveBeenCalledTimes(2));
    expect(screen.getByLabelText("Cuenta")).toHaveValue("");
    expect(screen.getByRole("option", { name: "Cuenta secundaria · Banco Dos · USD" })).toBeInTheDocument();
  });

  it("shows the empty state when there are no active accounts", async () => {
    accountService.getAccounts.mockResolvedValue([
      { ...ACCOUNT, is_active: false },
    ]);
    renderPage();

    expect(
      await screen.findByText(
        "Necesitas al menos una cuenta activa para consultar previsiones.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ver cuentas" })).toHaveAttribute(
      "href",
      "/accounts",
    );
    expect(forecastService.getForecast).not.toHaveBeenCalled();
  });
});
