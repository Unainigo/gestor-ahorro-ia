import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import CategoryBreakdown from "../components/common/CategoryBreakdown.jsx";
import MetricCard from "../components/common/MetricCard.jsx";
import RecommendationCard from "../components/common/RecommendationCard.jsx";
import { accountService } from "../services/accountService.js";
import { recommendationService } from "../services/recommendationService.js";
import { useAuth } from "../hooks/useAuth.js";
import {
  formatAnalysisPeriod,
  formatMoney,
  formatPercent,
  getCoverageLabel,
  getCoverageMessage,
  sortRecommendations,
} from "../utils/finance.js";

function isActiveAccount(account) {
  return account.is_active === true && !account.deleted_at;
}

function getNetTone(value) {
  const amount = Number(value);
  if (amount > 0) return "positive";
  if (amount < 0) return "negative";
  return "neutral";
}

export default function Dashboard() {
  const { user } = useAuth();
  const [accounts, setAccounts] = useState([]);
  const [recommendationData, setRecommendationData] = useState(null);
  const [selectedCurrency, setSelectedCurrency] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [accountsError, setAccountsError] = useState("");
  const [recommendationsError, setRecommendationsError] = useState("");

  useEffect(() => {
    let isCurrent = true;
    Promise.allSettled([
      accountService.getAccounts(),
      recommendationService.getRecommendations(),
    ]).then(([accountsResult, recommendationsResult]) => {
      if (!isCurrent) return;
      if (accountsResult.status === "fulfilled") {
        setAccounts(accountsResult.value);
      } else {
        setAccountsError("No se pudieron cargar tus cuentas. Inténtalo de nuevo.");
      }
      if (recommendationsResult.status === "fulfilled") {
        setRecommendationData(recommendationsResult.value);
      } else {
        setRecommendationsError(
          "No se pudo cargar el resumen financiero. Inténtalo de nuevo.",
        );
      }
      setIsLoading(false);
    });

    return () => {
      isCurrent = false;
    };
  }, []);

  const activeAccounts = useMemo(
    () => accounts.filter(isActiveAccount),
    [accounts],
  );
  const balanceByCurrency = useMemo(() => {
    const balances = new Map();
    activeAccounts.forEach((account) => {
      const balance = Number(account.current_balance);
      if (!Number.isFinite(balance) || !account.currency) return;
      balances.set(
        account.currency,
        (balances.get(account.currency) || 0) + balance,
      );
    });
    return [...balances.entries()];
  }, [activeAccounts]);
  const currencyGroups = recommendationData?.currency_groups || [];
  const manualMetrics =
    recommendationData?.manual_intervention_metrics;

  useEffect(() => {
    if (currencyGroups.length === 0) {
      setSelectedCurrency("");
      return;
    }
    if (!currencyGroups.some((group) => group.currency === selectedCurrency)) {
      setSelectedCurrency(currencyGroups[0].currency);
    }
  }, [currencyGroups, selectedCurrency]);

  const activeCurrency = currencyGroups.some(
    (group) => group.currency === selectedCurrency,
  )
    ? selectedCurrency
    : currencyGroups[0]?.currency;
  const selectedGroup = currencyGroups.find(
    (group) => group.currency === activeCurrency,
  );
  const period = formatAnalysisPeriod(
    selectedGroup?.analysis_window || recommendationData?.analysis_window,
  );
  const highlightedRecommendations = sortRecommendations(
    selectedGroup?.recommendations || [],
  ).slice(0, 3);

  return (
    <section className="feature-page dashboard-page" aria-labelledby="dashboard-title">
      <header className="page-heading">
        <div>
          <p className="eyebrow">Tu resumen financiero</p>
          <h1 id="dashboard-title">Hola, {user?.first_name}</h1>
          <p>
            Consulta tus cuentas y una visión clara de tus movimientos recientes.
          </p>
          {period && <p className="period-label">Periodo analizado: {period}</p>}
        </div>
      </header>

      {accountsError && (
        <p className="notice notice--error" role="alert">
          {accountsError}
        </p>
      )}
      {recommendationsError && (
        <p className="notice notice--error" role="alert">
          {recommendationsError}
        </p>
      )}

      {isLoading ? (
        <p className="loading-message" role="status">
          Cargando tu resumen financiero…
        </p>
      ) : (
        <>
          <section aria-labelledby="accounts-summary-title">
            <div className="section-heading">
              <div>
                <h2 id="accounts-summary-title">Tus cuentas</h2>
                <p>
                  {accountsError
                    ? "Cuentas activas: no disponible"
                    : `${activeAccounts.length} ${
                        activeAccounts.length === 1
                          ? "cuenta activa"
                          : "cuentas activas"
                      }`}
                </p>
              </div>
              <Link className="button button--quiet" to="/accounts">
                Ver cuentas
              </Link>
            </div>
            {accountsError ? (
              <p className="empty-inline">
                No podemos mostrar los saldos hasta que se carguen tus cuentas.
              </p>
            ) : activeAccounts.length === 0 ? (
              <div className="empty-state">
                <h3>No tienes cuentas activas</h3>
                <p>
                  Añade una cuenta para consultar saldos y registrar movimientos.
                </p>
                <Link className="button button--primary" to="/accounts">
                  Crear una cuenta
                </Link>
              </div>
            ) : (
              <div className="balance-grid">
                {balanceByCurrency.map(([currency, total]) => (
                  <article className="balance-card" key={currency}>
                    <span>Saldo total en {currency}</span>
                    <strong>{formatMoney(total, currency)}</strong>
                  </article>
                ))}
              </div>
            )}
          </section>

          {manualMetrics && (
            <section
              className="dashboard-summary"
              aria-labelledby="classification-quality-title"
            >
              <div className="section-heading">
                <div>
                  <h2 id="classification-quality-title">
                    Calidad de importación y clasificación
                  </h2>
                  <p>Movimientos importados y trabajo manual requerido</p>
                </div>
              </div>
              <div className="metric-grid">
                <MetricCard
                  label="Importados"
                  value={manualMetrics.imported_movements}
                />
                <MetricCard
                  label="Clasificados automáticamente"
                  value={manualMetrics.automatically_classified_movements}
                />
                <MetricCard
                  label="Pendientes de revisión"
                  value={manualMetrics.pending_review_movements}
                  tone="negative"
                />
                <MetricCard
                  label="Corregidos manualmente"
                  value={manualMetrics.manually_corrected_movements}
                  tone="info"
                />
                <MetricCard
                  label="Intervención manual"
                  value={`${Number(
                    manualMetrics.manual_intervention_pct,
                  ).toFixed(2).replace(".", ",")} %`}
                  detail={`${manualMetrics.manual_intervention_movements} movimientos`}
                  tone="negative"
                />
              </div>
            </section>
          )}

          {currencyGroups.length > 0 && (
            <section className="dashboard-summary" aria-labelledby="financial-summary-title">
              <div className="section-heading">
                <div>
                  <h2 id="financial-summary-title">Resumen financiero</h2>
                  {selectedGroup && (
                    <p>
                      {selectedGroup.total_movements} movimientos analizados
                      {period ? ` · ${period}` : ""}
                    </p>
                  )}
                </div>
                {currencyGroups.length > 1 ? (
                  <label className="field dashboard-currency" htmlFor="dashboard-currency">
                    <span>Resumen</span>
                    <select
                      id="dashboard-currency"
                      onChange={(event) => setSelectedCurrency(event.target.value)}
                      value={activeCurrency}
                    >
                      {currencyGroups.map((group) => (
                        <option key={group.currency} value={group.currency}>
                          {group.currency}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : (
                  <p className="selected-currency-label">
                    Resumen: {currencyGroups[0].currency}
                  </p>
                )}
              </div>

              {selectedGroup && (
                <>
                  <div className="metric-grid">
                    <MetricCard
                      detail="Ingresos del periodo"
                      label="Ingresos"
                      tone="positive"
                      value={formatMoney(selectedGroup.total_income, selectedGroup.currency)}
                    />
                    <MetricCard
                      detail="Gastos del periodo"
                      label="Gastos"
                      value={formatMoney(
                        Math.abs(Number(selectedGroup.total_expenses)),
                        selectedGroup.currency,
                      )}
                    />
                    <MetricCard
                      detail="Ingresos menos gastos"
                      label="Flujo neto"
                      tone={getNetTone(selectedGroup.net_cashflow)}
                      value={formatMoney(selectedGroup.net_cashflow, selectedGroup.currency)}
                    />
                    <MetricCard
                      detail="Del periodo analizado"
                      label="Tasa de ahorro"
                      tone={
                        Number(selectedGroup.savings_rate_pct) < 0
                          ? "negative"
                          : selectedGroup.savings_rate_pct == null
                            ? "neutral"
                            : "positive"
                      }
                      value={
                        selectedGroup.savings_rate_pct == null
                          ? "No disponible"
                          : `${formatPercent(selectedGroup.savings_rate_pct)} %`
                      }
                    />
                  </div>

                  <div
                    className={`coverage-panel coverage-panel--${String(
                      selectedGroup.coverage_level || "unknown",
                    ).toLowerCase()}`}
                    aria-label="Cobertura del análisis"
                  >
                    <div>
                      <strong>{getCoverageLabel(selectedGroup.coverage_level)}</strong>
                      <p>{getCoverageMessage(selectedGroup.coverage_level)}</p>
                    </div>
                    <p className="coverage-panel__percentage">
                      Movimientos categorizados:{" "}
                      <strong>
                        {formatPercent(
                          selectedGroup.categorization_coverage_pct,
                        )}{" "}
                        %
                      </strong>
                    </p>
                  </div>

                  <div className="dashboard-detail-grid">
                    <section className="surface-card" aria-labelledby="spending-title">
                      <div className="section-heading section-heading--compact">
                        <div>
                          <h2 id="spending-title">Distribución del gasto</h2>
                          <p>Gastos categorizados del periodo</p>
                        </div>
                      </div>
                      <CategoryBreakdown
                        categories={selectedGroup.category_breakdown}
                        currency={selectedGroup.currency}
                      />
                    </section>

                    <section className="surface-card" aria-labelledby="recommendations-title">
                      <div className="section-heading section-heading--compact">
                        <div>
                          <h2 id="recommendations-title">
                            Recomendaciones destacadas
                          </h2>
                          <p>Basadas en los datos de esta moneda</p>
                        </div>
                      </div>
                      {highlightedRecommendations.length > 0 ? (
                        <div className="recommendation-list">
                          {highlightedRecommendations.map((recommendation, index) => (
                            <RecommendationCard
                              key={`${recommendation.code || recommendation.title}-${index}`}
                              recommendation={recommendation}
                            />
                          ))}
                        </div>
                      ) : (
                        <p className="empty-inline">
                          No hay recomendaciones destacadas para este periodo.
                        </p>
                      )}
                      <Link
                        className="text-link"
                        to="/recommendations"
                      >
                        Ver todas las recomendaciones
                      </Link>
                    </section>
                  </div>
                </>
              )}
            </section>
          )}
          {currencyGroups.length === 0 && !recommendationsError && (
            <section className="surface-card" aria-labelledby="recommendations-title">
              <div className="section-heading section-heading--compact">
                <div>
                  <h2 id="recommendations-title">
                    Recomendaciones destacadas
                  </h2>
                </div>
              </div>
              <p className="empty-inline">
                Todavía no hay recomendaciones disponibles para este análisis.
              </p>
              <Link className="text-link" to="/recommendations">
                Ver todas las recomendaciones
              </Link>
            </section>
          )}

          <section aria-labelledby="quick-actions-title">
            <div className="section-heading">
              <div>
                <h2 id="quick-actions-title">Accesos rápidos</h2>
                <p>Continúa con lo que necesitas hacer.</p>
              </div>
            </div>
            <div className="quick-actions">
              <Link className="quick-action" to="/accounts">Ver cuentas</Link>
              <Link className="quick-action" to="/transactions">Ver movimientos</Link>
              <Link className="quick-action" to="/transactions">Importar extracto</Link>
              <Link className="quick-action" to="/forecast">Ver previsiones</Link>
              <Link className="quick-action" to="/recommendations">
                Ver recomendaciones
              </Link>
            </div>
          </section>
        </>
      )}
    </section>
  );
}
