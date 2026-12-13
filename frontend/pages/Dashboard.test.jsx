import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import Dashboard from "./Dashboard.jsx";
import { accountService } from "../services/accountService.js";
import { recommendationService } from "../services/recommendationService.js";

vi.mock("../services/accountService.js", () => ({
  accountService: { getAccounts: vi.fn() },
}));
vi.mock("../services/recommendationService.js", () => ({
  recommendationService: { getRecommendations: vi.fn() },
}));
vi.mock("../hooks/useAuth.js", () => ({
  useAuth: () => ({ user: { first_name: "Ana" } }),
}));
vi.mock("recharts", () => ({
  Cell: () => null,
  Pie: ({ data }) => <div data-testid="pie-data">{data.map((item) => item.label).join(",")}</div>,
  PieChart: ({ children }) => <div>{children}</div>,
  ResponsiveContainer: ({ children }) => <div>{children}</div>,
  Tooltip: () => null,
}));

const ACCOUNTS = [
  { id: "eur-1", name: "EUR", currency: "EUR", current_balance: 100, is_active: true },
  { id: "eur-2", name: "EUR secundaria", currency: "EUR", current_balance: 20, is_active: true },
  { id: "usd-1", name: "USD", currency: "USD", current_balance: 1000, is_active: true },
  { id: "inactive", name: "Inactiva", currency: "EUR", current_balance: 500, is_active: false },
];

function group(currency, overrides = {}) {
  return {
    currency,
    account_count: 1,
    analysis_window: {
      months: 6,
      from: "2026-03-01",
      to: "2026-08-31",
    },
    total_movements: 10,
    categorized_movements: 8,
    uncategorized_movements: 2,
    categorization_coverage_pct: 80,
    coverage_pct: 80,
    coverage_level: "HIGH",
    total_income: 1200,
    total_expenses: 800,
    net_cashflow: 400,
    savings_rate_pct: 33.3,
    category_breakdown: [],
    recommendations: [],
    ...overrides,
  };
}

function renderDashboard() {
  return render(
    <MemoryRouter>
      <Dashboard />
    </MemoryRouter>,
  );
}

describe("Dashboard", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    accountService.getAccounts.mockResolvedValue(ACCOUNTS);
    recommendationService.getRecommendations.mockResolvedValue({
      analysis_window: { months: 6, from: null, to: null },
      currency_groups: [group("EUR")],
      manual_intervention_metrics: {
        imported_movements: 10,
        automatically_classified_movements: 6,
        pending_review_movements: 2,
        manually_corrected_movements: 2,
        manual_intervention_movements: 4,
        manual_intervention_pct: 40,
      },
    });
  });

  it("loads only accounts and recommendations and greets the authenticated user", async () => {
    renderDashboard();

    expect(await screen.findByRole("heading", { name: "Hola, Ana" })).toBeInTheDocument();
    expect(accountService.getAccounts).toHaveBeenCalledTimes(1);
    expect(recommendationService.getRecommendations).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/Periodo analizado: Del 1 mar 2026/)).toBeInTheDocument();
  });

  it("shows manual intervention metrics for imported movements", async () => {
    renderDashboard();

    expect(
      await screen.findByRole("heading", {
        name: "Calidad de importación y clasificación",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("Importados").closest("article")).toHaveTextContent("10");
    expect(
      screen.getByText("Clasificados automáticamente").closest("article"),
    ).toHaveTextContent("6");
    expect(
      screen.getByText("Pendientes de revisión").closest("article"),
    ).toHaveTextContent("2");
    expect(
      screen.getByText("Corregidos manualmente").closest("article"),
    ).toHaveTextContent("2");
    expect(
      screen.getByText("Intervención manual").closest("article"),
    ).toHaveTextContent("40,00 %");
  });

  it("counts active accounts and keeps balances separated by currency", async () => {
    renderDashboard();

    expect(await screen.findByText("3 cuentas activas")).toBeInTheDocument();
    expect(screen.getByText("Saldo total en EUR")).toBeInTheDocument();
    expect(screen.getByText(/^120,00\s+€$/)).toBeInTheDocument();
    expect(screen.getByText("Saldo total en USD")).toBeInTheDocument();
    expect(screen.getByText(/^1000,00\s+US\$$/)).toBeInTheDocument();
    expect(screen.queryByText("inactive")).not.toBeInTheDocument();
  });

  it("changes financial metrics, chart and recommendations with the currency selector", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      analysis_window: { months: 6, from: null, to: null },
      currency_groups: [
        group("EUR", { total_income: 100, recommendations: [] }),
        group("USD", {
          total_income: 2000,
          category_breakdown: [
            {
              name: "Supermercado",
              training_label: "supermarket",
              amount: 40,
              percentage_of_categorized_expenses: 40,
            },
          ],
          recommendations: [
            {
              code: "USD_HINT",
              priority: "HIGH",
              title: "Revisa este gasto",
              message: "Mensaje para USD.",
              category_training_label: "restaurant",
            },
          ],
        }),
      ],
    });
    renderDashboard();

    await screen.findByRole("heading", { name: "Resumen financiero" });
    fireEvent.change(screen.getByLabelText("Resumen"), {
      target: { value: "USD" },
    });

    expect(screen.getByText(/^2000,00\s+US\$$/)).toBeInTheDocument();
    expect(screen.getByText("Revisa este gasto")).toBeInTheDocument();
    expect(screen.getByText(/Categoría: Restaurantes/)).toBeInTheDocument();
    expect(screen.queryByText(/^100,00\s+€$/)).not.toBeInTheDocument();
  });

  it.each([
    ["HIGH", "Cobertura alta", "La mayor parte de tus movimientos está categorizada."],
    [
      "MEDIUM",
      "Cobertura media",
      "Una parte de tus movimientos todavía no está categorizada. El análisis puede mejorar a medida que aumente la cobertura.",
    ],
    [
      "LOW",
      "Cobertura limitada",
      "Este análisis se basa solo en una parte de tus movimientos. Interpreta las recomendaciones como orientativas.",
    ],
  ])("presents %s coverage with the required message", async (level, label, message) => {
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [
        group("EUR", {
          coverage_level: level,
          categorization_coverage_pct: 22.5,
          savings_rate_pct: null,
        }),
      ],
    });
    const { container } = renderDashboard();

    expect(await screen.findByText(label)).toBeInTheDocument();
    expect(screen.getByText(message)).toBeInTheDocument();
    expect(screen.getByText("22,5 %")).toBeInTheDocument();
    expect(screen.getByText("No disponible")).toBeInTheDocument();
    expect(container.querySelector(".coverage-panel")).toHaveClass(
      `coverage-panel--${level.toLowerCase()}`,
    );
    expect(screen.queryByText(/confianza/i)).not.toBeInTheDocument();
    if (level === "LOW") {
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    }
  });

  it("sorts priorities, shows at most three recommendations and hides evidence", async () => {
    const items = [
      { code: "low", priority: "LOW", title: "Baja", message: "Baja" },
      { code: "medium", priority: "MEDIUM", title: "Media", message: "Media" },
      { code: "high", priority: "HIGH", title: "Alta", message: "Alta" },
      {
        code: "critical",
        priority: "CRITICAL",
        title: "Crítica",
        message: "Crítica",
        evidence: { net_cashflow: -500 },
      },
    ];
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [group("EUR", { recommendations: items })],
    });
    renderDashboard();

    const list = await screen.findByRole("heading", {
      name: "Recomendaciones destacadas",
    });
    const cards = list.closest("section").querySelectorAll(".recommendation-card");
    expect([...cards].map((card) => card.querySelector("h3").textContent)).toEqual([
      "Crítica",
      "Alta",
      "Media",
    ]);
    expect(cards).toHaveLength(3);
    expect(screen.queryByText(JSON.stringify(items[3].evidence))).not.toBeInTheDocument();
  });

  it("renders a donut with a readable category list without exposing training labels", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [
        group("EUR", {
          category_breakdown: [
            {
              name: "Supermercado",
              training_label: "supermarket",
              amount: 25,
              percentage_of_categorized_expenses: 50,
            },
          ],
        }),
      ],
    });
    renderDashboard();

    expect(await screen.findByTestId("pie-data")).toHaveTextContent("Supermercado");
    expect(screen.getByText(/25,00\s+€\s+·\s+50 %/)).toBeInTheDocument();
    expect(screen.queryByText("supermarket")).not.toBeInTheDocument();
  });

  it("shows a create-account empty state and keeps quick actions available", async () => {
    accountService.getAccounts.mockResolvedValue([]);
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [],
    });
    renderDashboard();

    expect(await screen.findByText("No tienes cuentas activas")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Todavía no hay recomendaciones disponibles para este análisis.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Crear una cuenta" })).toHaveAttribute(
      "href",
      "/accounts",
    );
    expect(screen.getByRole("link", { name: "Ver movimientos" })).toHaveAttribute(
      "href",
      "/transactions",
    );
    expect(screen.getByRole("link", { name: "Importar extracto" })).toHaveAttribute(
      "href",
      "/transactions",
    );
    expect(screen.getByRole("link", { name: "Ver previsiones" })).toHaveAttribute(
      "href",
      "/forecast",
    );
    expect(
      screen.getByRole("link", { name: "Ver recomendaciones" }),
    ).toHaveAttribute("href", "/recommendations");
  });

  it("treats an empty recommendation list as a valid state", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [group("EUR", { recommendations: [] })],
    });
    renderDashboard();

    expect(
      await screen.findByText("No hay recomendaciones destacadas para este periodo."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("does not mistake an accounts request failure for an empty account list", async () => {
    accountService.getAccounts.mockRejectedValue(new Error("network"));
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [],
    });
    renderDashboard();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No se pudieron cargar tus cuentas.",
    );
    expect(screen.queryByText("No tienes cuentas activas")).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Crear una cuenta" })).not.toBeInTheDocument();
  });
});
