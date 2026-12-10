import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import Recommendations from "./Recommendations.jsx";
import { recommendationService } from "../services/recommendationService.js";

vi.mock("../services/recommendationService.js", () => ({
  recommendationService: { getRecommendations: vi.fn() },
}));
vi.mock("recharts", () => ({
  Cell: () => null,
  Pie: ({ data }) => <div data-testid="pie-data">{data.map((item) => item.label).join(",")}</div>,
  PieChart: ({ children }) => <div>{children}</div>,
  ResponsiveContainer: ({ children }) => <div>{children}</div>,
  Tooltip: () => null,
}));

function category(overrides = {}) {
  return {
    name: "Alimentación",
    training_label: "supermarket",
    ine_code: "INE-01",
    ine_name: "Alimentos",
    amount: 250,
    movement_count: 7,
    percentage_of_categorized_expenses: 25,
    ...overrides,
  };
}

function group(currency, overrides = {}) {
  return {
    currency,
    account_count: 2,
    analysis_window: { months: 6, from: "2026-03-01", to: "2026-08-31" },
    total_movements: 20,
    categorized_movements: 15,
    uncategorized_movements: 5,
    categorization_coverage_pct: 75,
    coverage_pct: 99,
    coverage_level: "MEDIUM",
    total_income: 1500,
    total_expenses: 1000,
    net_cashflow: 500,
    savings_rate_pct: 33.3,
    category_breakdown: [category()],
    recommendations: [
      {
        code: "LOW",
        priority: "LOW",
        title: "Sugerencia baja",
        message: "Mensaje orientativo.",
        evidence: { internal: 123 },
      },
      {
        code: "CRITICAL",
        priority: "CRITICAL",
        title: "Sugerencia crítica",
        message: "Revisa un área de gasto.",
        category_training_label: "restaurant",
        ine_code: "INE-02",
        ine_name: "Restaurantes y hoteles",
        evidence: { amount: 999 },
      },
      {
        code: "HIGH",
        priority: "HIGH",
        title: "Sugerencia alta",
        message: "Mensaje de prioridad alta.",
      },
    ],
    ...overrides,
  };
}

function renderPage() {
  return render(
    <MemoryRouter>
      <Recommendations />
    </MemoryRouter>,
  );
}

describe("Recommendations page", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    recommendationService.getRecommendations.mockResolvedValue({
      analysis_window: { months: 6, from: null, to: null },
      currency_groups: [group("EUR")],
    });
  });

  it("loads the M08 endpoint once and presents a group's financial summary", async () => {
    renderPage();

    expect(
      await screen.findByRole("heading", { name: "Resumen en EUR" }),
    ).toBeInTheDocument();
    expect(recommendationService.getRecommendations).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Ingresos")).toBeInTheDocument();
    expect(screen.getByText(/2 cuentas · Del 1 mar 2026 al 31 ago 2026/)).toBeInTheDocument();
  });

  it("switches currency groups without mixing financial values", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      analysis_window: { months: 6, from: "2026-03-01", to: "2026-08-31" },
      currency_groups: [
        group("EUR", { total_income: 1000 }),
        group("USD", { total_income: 5000 }),
      ],
    });
    renderPage();

    await screen.findByRole("heading", { name: "Resumen en EUR" });
    fireEvent.change(screen.getByLabelText("Resumen por moneda"), {
      target: { value: "USD" },
    });

    expect(screen.getByRole("heading", { name: "Resumen en USD" })).toBeInTheDocument();
    expect(screen.getByText(/^5000,00\s+US\$$/)).toBeInTheDocument();
    expect(screen.queryByText("1.000,00 €")).not.toBeInTheDocument();
  });

  it("uses categorization coverage and never presents the redundant percentage", async () => {
    renderPage();

    expect(await screen.findByText("Cobertura media")).toBeInTheDocument();
    expect(screen.getByText(/Movimientos categorizados/)).toBeInTheDocument();
    expect(screen.getByText("75 %")).toBeInTheDocument();
    expect(screen.queryByText("99 %")).not.toBeInTheDocument();
    expect(screen.getByText("Categorizados")).toBeInTheDocument();
    expect(screen.getByText("Sin categorizar")).toBeInTheDocument();
    expect(screen.getByText("Total de movimientos")).toBeInTheDocument();
    expect(screen.queryByText(/confianza|precisión del modelo|calidad de IA/i)).not.toBeInTheDocument();
  });

  it("sorts all recommendations, shows INE only as classification and hides evidence", async () => {
    renderPage();

    const criticalTitle = await screen.findByRole("heading", {
      name: "Sugerencia crítica",
    });
    const cards = criticalTitle.closest(".recommendation-list").querySelectorAll(
      ".recommendation-card",
    );
    expect([...cards].map((card) => card.querySelector("h3").textContent)).toEqual([
      "Sugerencia crítica",
      "Sugerencia alta",
      "Sugerencia baja",
    ]);
    expect(cards).toHaveLength(3);
    expect(screen.getByText("Clasificación INE: Restaurantes y hoteles (INE-02)")).toBeInTheDocument();
    expect(screen.queryByText("supermarket")).not.toBeInTheDocument();
    expect(screen.queryByText(/media del INE|más que la media|menos que la media/i)).not.toBeInTheDocument();
    expect(screen.queryByText('{"internal":123}')).not.toBeInTheDocument();
  });

  it("shows category name, amount, share, count and INE classification in the textual breakdown", async () => {
    renderPage();

    expect(await screen.findByTestId("pie-data")).toHaveTextContent("Alimentación");
    const list = screen.getByRole("list", { name: "Detalle por categoría" });
    expect(within(list).getByText("Alimentación")).toBeInTheDocument();
    expect(within(list).getByText(/250,00\s+€\s+·\s+25 %/)).toBeInTheDocument();
    expect(within(list).getByText("7 movimientos")).toBeInTheDocument();
    expect(within(list).getByText("Clasificación INE: Alimentos (INE-01)")).toBeInTheDocument();
  });

  it("treats an empty recommendation list as valid and offers no false error", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      currency_groups: [group("EUR", { recommendations: [] })],
    });
    renderPage();

    expect(
      await screen.findByText(
        "No hemos detectado recomendaciones con las reglas actuales.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(/Dashboard y las previsiones/)).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("shows the no-data state and links to accounts and movements", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      analysis_window: { months: 6, from: null, to: null },
      currency_groups: [],
    });
    renderPage();

    expect(
      await screen.findByText(
        "Todavía no hay datos suficientes para generar recomendaciones.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ver cuentas" })).toHaveAttribute(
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
  });

  it("falls back to the currency group's period when root dates are null", async () => {
    recommendationService.getRecommendations.mockResolvedValue({
      analysis_window: { months: 6, from: null, to: null },
      currency_groups: [
        group("EUR", {
          analysis_window: { months: 6, from: "2026-04-01", to: "2026-09-30" },
        }),
      ],
    });
    renderPage();

    expect(
      await screen.findByText(
        "Periodo analizado: Del 1 abr 2026 al 30 sept 2026",
      ),
    ).toBeInTheDocument();
  });
});
