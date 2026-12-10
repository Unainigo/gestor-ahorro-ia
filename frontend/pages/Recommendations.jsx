import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import CategoryBreakdown from "../components/common/CategoryBreakdown.jsx";
import MetricCard from "../components/common/MetricCard.jsx";
import RecommendationCard from "../components/common/RecommendationCard.jsx";
import { recommendationService } from "../services/recommendationService.js";
import {
  formatAnalysisPeriod,
  formatMoney,
  formatPercent,
  getCoverageLabel,
  getCoverageMessage,
  sortRecommendations,
} from "../utils/finance.js";

function valueTone(value) {
  const amount = Number(value);
  return amount > 0 ? "positive" : amount < 0 ? "negative" : "neutral";
}

export default function Recommendations() {
  const [data, setData] = useState(null);
  const [selectedCurrency, setSelectedCurrency] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isCurrent = true;
    recommendationService
      .getRecommendations()
      .then((response) => {
        if (isCurrent) setData(response);
      })
      .catch(() => {
        if (isCurrent) {
          setError("No se pudieron cargar las recomendaciones. Inténtalo de nuevo.");
        }
      })
      .finally(() => {
        if (isCurrent) setIsLoading(false);
      });

    return () => {
      isCurrent = false;
    };
  }, []);

  const groups = data?.currency_groups || [];
  useEffect(() => {
    if (groups.length === 0) {
      setSelectedCurrency("");
    } else if (!groups.some((group) => group.currency === selectedCurrency)) {
      setSelectedCurrency(groups[0].currency);
    }
  }, [groups, selectedCurrency]);

  const activeCurrency = groups.some(
    (group) => group.currency === selectedCurrency,
  )
    ? selectedCurrency
    : groups[0]?.currency;
  const selectedGroup = groups.find(
    (group) => group.currency === activeCurrency,
  );
  const rootHasDates = Boolean(
    data?.analysis_window?.from || data?.analysis_window?.to,
  );
  const period = formatAnalysisPeriod(
    rootHasDates
      ? data.analysis_window
      : selectedGroup?.analysis_window || data?.analysis_window,
  );
  const recommendations = sortRecommendations(
    selectedGroup?.recommendations || [],
  );

  return (
    <section className="feature-page" aria-labelledby="recommendations-title">
      <header className="page-heading">
        <div>
          <p className="eyebrow">Orientación financiera</p>
          <h1 id="recommendations-title">Recomendaciones</h1>
          <p>Ideas concretas basadas en los movimientos categorizados.</p>
          {period && <p className="period-label">Periodo analizado: {period}</p>}
        </div>
      </header>

      {error && (
        <p className="notice notice--error" role="alert">
          {error}
        </p>
      )}
      {isLoading ? (
        <p className="loading-message" role="status">
          Analizando tus movimientos…
        </p>
      ) : error ? null : groups.length === 0 ? (
        <div className="empty-state">
          <h2>Todavía no hay datos suficientes para generar recomendaciones.</h2>
          <p>
            Registra o importa movimientos para obtener un análisis de tus
            finanzas.
          </p>
          <div className="form-actions">
            <Link className="button button--quiet" to="/accounts">
              Ver cuentas
            </Link>
            <Link className="button button--quiet" to="/transactions">
              Ver movimientos
            </Link>
            <Link className="button button--primary" to="/transactions">
              Importar extracto
            </Link>
          </div>
        </div>
      ) : (
        <>
          {groups.length > 1 && (
            <div className="surface-card recommendation-selector">
              <label className="field" htmlFor="recommendation-currency">
                <span>Resumen por moneda</span>
                <select
                  id="recommendation-currency"
                  onChange={(event) => setSelectedCurrency(event.target.value)}
                  value={activeCurrency}
                >
                  {groups.map((group) => (
                    <option key={group.currency} value={group.currency}>
                      {group.currency}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          )}

          {selectedGroup && (
            <>
              <section aria-labelledby="recommendation-summary-title">
                <div className="section-heading">
                  <div>
                    <h2 id="recommendation-summary-title">
                      Resumen en {selectedGroup.currency}
                    </h2>
                    <p>
                      {selectedGroup.account_count}{" "}
                      {selectedGroup.account_count === 1 ? "cuenta" : "cuentas"}
                      {period ? ` · ${period}` : ""}
                    </p>
                  </div>
                  {groups.length === 1 && (
                    <span className="selected-currency-label">
                      {selectedGroup.currency}
                    </span>
                  )}
                </div>
                <div className="metric-grid">
                  <MetricCard
                    detail="Movimientos del periodo"
                    label="Ingresos"
                    tone="positive"
                    value={formatMoney(
                      selectedGroup.total_income,
                      selectedGroup.currency,
                    )}
                  />
                  <MetricCard
                    detail="Movimientos del periodo"
                    label="Gastos"
                    value={formatMoney(
                      Math.abs(Number(selectedGroup.total_expenses)),
                      selectedGroup.currency,
                    )}
                  />
                  <MetricCard
                    detail="Ingresos menos gastos"
                    label="Flujo neto"
                    tone={valueTone(selectedGroup.net_cashflow)}
                    value={formatMoney(
                      selectedGroup.net_cashflow,
                      selectedGroup.currency,
                    )}
                  />
                  <MetricCard
                    detail="Del periodo analizado"
                    label="Tasa de ahorro"
                    tone={valueTone(selectedGroup.savings_rate_pct)}
                    value={
                      selectedGroup.savings_rate_pct == null
                        ? "No disponible"
                        : `${formatPercent(selectedGroup.savings_rate_pct)} %`
                    }
                  />
                </div>
              </section>

              <section
                className={`coverage-panel coverage-panel--${String(
                  selectedGroup.coverage_level || "unknown",
                ).toLowerCase()}`}
                aria-label="Cobertura del análisis"
              >
                <div>
                  <strong>{getCoverageLabel(selectedGroup.coverage_level)}</strong>
                  <p>{getCoverageMessage(selectedGroup.coverage_level)}</p>
                </div>
                <dl className="coverage-stats">
                  <div>
                    <dt>Movimientos categorizados</dt>
                    <dd>
                      {formatPercent(
                        selectedGroup.categorization_coverage_pct,
                      )}{" "}
                      %
                    </dd>
                  </div>
                  <div>
                    <dt>Categorizados</dt>
                    <dd>{selectedGroup.categorized_movements}</dd>
                  </div>
                  <div>
                    <dt>Sin categorizar</dt>
                    <dd>{selectedGroup.uncategorized_movements}</dd>
                  </div>
                  <div>
                    <dt>Total de movimientos</dt>
                    <dd>{selectedGroup.total_movements}</dd>
                  </div>
                </dl>
              </section>

              <section
                className="surface-card"
                aria-labelledby="recommendation-list-title"
              >
                <div className="section-heading section-heading--compact">
                  <div>
                    <h2 id="recommendation-list-title">
                      Recomendaciones para {selectedGroup.currency}
                    </h2>
                    <p>
                      Las sugerencias se basan únicamente en los datos de tu
                      propio grupo de moneda.
                    </p>
                  </div>
                </div>
                {recommendations.length > 0 ? (
                  <div className="recommendation-list recommendation-list--full">
                    {recommendations.map((recommendation, index) => (
                      <RecommendationCard
                        key={`${recommendation.code || recommendation.title}-${index}`}
                        recommendation={recommendation}
                        showIne
                      />
                    ))}
                  </div>
                ) : (
                  <div className="notice notice--info" role="status">
                    <p>No hemos detectado recomendaciones con las reglas actuales.</p>
                    <p>
                      Puedes seguir consultando tu evolución financiera desde el
                      Dashboard y las previsiones.
                    </p>
                  </div>
                )}
              </section>

              <section
                className="surface-card"
                aria-labelledby="recommendation-categories-title"
              >
                <div className="section-heading section-heading--compact">
                  <div>
                    <h2 id="recommendation-categories-title">
                      Gasto categorizado
                    </h2>
                    <p>
                      Distribución por categoría en {selectedGroup.currency}.
                    </p>
                  </div>
                </div>
                <CategoryBreakdown
                  categories={selectedGroup.category_breakdown}
                  currency={selectedGroup.currency}
                  showIne
                  showMovementCount
                />
              </section>
            </>
          )}
        </>
      )}
    </section>
  );
}
