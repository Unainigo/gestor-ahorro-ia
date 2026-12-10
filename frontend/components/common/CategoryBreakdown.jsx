import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import { formatMoney, formatPercent, getCategoryLabel } from "../../utils/finance.js";

const CHART_COLORS = [
  "#1649a8",
  "#16794a",
  "#9a5a00",
  "#7252a3",
  "#087e8b",
  "#a43c5b",
  "#53657d",
  "#b36b00",
];

export default function CategoryBreakdown({
  categories = [],
  currency,
  showMovementCount = false,
  showIne = false,
}) {
  const data = categories
    .map((category) => ({
      amount: Number(category.amount),
      label: getCategoryLabel(category),
      original: category,
    }))
    .filter((category) => Number.isFinite(category.amount) && category.amount > 0);

  if (data.length === 0) {
    return (
      <p className="empty-inline">
        Todavía no hay gastos categorizados suficientes para mostrar una distribución.
      </p>
    );
  }

  return (
    <div className="category-breakdown">
      <div
        aria-hidden="true"
        className="category-breakdown__chart"
      >
        <ResponsiveContainer width="100%" height={260}>
          <PieChart>
            <Pie
              data={data}
              dataKey="amount"
              innerRadius="58%"
              nameKey="label"
              outerRadius="82%"
              paddingAngle={2}
            >
              {data.map((entry, index) => (
                <Cell
                  fill={CHART_COLORS[index % CHART_COLORS.length]}
                  key={`${entry.label}-${index}`}
                />
              ))}
            </Pie>
            <Tooltip
              formatter={(value, _name, item) => [
                formatMoney(value, currency),
                item?.payload?.label || "Gasto",
              ]}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <ul className="category-breakdown__list" aria-label="Detalle por categoría">
        {data.map(({ label, amount, original }, index) => (
          <li key={`${label}-${index}`}>
            <div className="category-breakdown__heading">
              <span
                aria-hidden="true"
                className="category-breakdown__swatch"
                style={{ backgroundColor: CHART_COLORS[index % CHART_COLORS.length] }}
              />
              <strong>{label}</strong>
            </div>
            <p>
              {formatMoney(amount, currency)} ·{" "}
              {Number.isFinite(Number(original.percentage_of_categorized_expenses))
                ? `${formatPercent(original.percentage_of_categorized_expenses)} %`
                : "Porcentaje no disponible"}
            </p>
            {showMovementCount && (
              <p>
                {original.movement_count ?? 0}{" "}
                {Number(original.movement_count) === 1 ? "movimiento" : "movimientos"}
              </p>
            )}
            {showIne && original.ine_name && (
              <p className="category-breakdown__ine">
                Clasificación INE: {original.ine_name}
                {original.ine_code ? ` (${original.ine_code})` : ""}
              </p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
