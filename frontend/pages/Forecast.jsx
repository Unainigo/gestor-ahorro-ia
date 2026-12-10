import { useEffect, useMemo, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { accountService } from "../services/accountService.js";
import { forecastService } from "../services/forecastService.js";
import { formatMoney, formatMonth, isNotFoundError } from "../utils/finance.js";

function getActiveAccounts(accounts) {
  return accounts.filter(
    (account) => account.is_active === true && !account.deleted_at,
  );
}

function getPreferredAccountId(location) {
  return (
    location.state?.accountId ||
    location.state?.account_id ||
    new URLSearchParams(location.search).get("account_id") ||
    ""
  );
}

function horizonValue(summary, months, property) {
  const value = summary?.find((item) => item.horizon_months === months)?.[property];
  return value == null ? null : value;
}

function formatHorizonMoney(summary, months, property, currency) {
  const value = horizonValue(summary, months, property);
  return value == null ? "—" : formatMoney(value, currency);
}

function formatCompact(value) {
  return new Intl.NumberFormat("es-ES", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(Number(value));
}

function valueTone(value) {
  const amount = Number(value);
  return amount > 0 ? "positive" : amount < 0 ? "negative" : "neutral";
}

export default function Forecast() {
  const location = useLocation();
  const preferredAccountId = getPreferredAccountId(location);
  const [accounts, setAccounts] = useState([]);
  const [accountsLoading, setAccountsLoading] = useState(true);
  const [accountsLoaded, setAccountsLoaded] = useState(false);
  const [accountsError, setAccountsError] = useState("");
  const [selectedAccountId, setSelectedAccountId] = useState(preferredAccountId);
  const [forecast, setForecast] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let isCurrent = true;
    accountService
      .getAccounts()
      .then((data) => {
        if (!isCurrent) return;
        const activeAccounts = getActiveAccounts(data);
        setAccounts(activeAccounts);
        setSelectedAccountId((current) => {
          const preferred = activeAccounts.find(
            (account) => account.id === preferredAccountId,
          );
          if (preferred) return preferred.id;
          const currentAccount = activeAccounts.find(
            (account) => account.id === current,
          );
          return currentAccount?.id || activeAccounts[0]?.id || "";
        });
      })
      .catch(() => {
        if (isCurrent) {
          setAccountsError("No se pudieron cargar las cuentas. Inténtalo de nuevo.");
        }
      })
      .finally(() => {
        if (isCurrent) {
          setAccountsLoading(false);
          setAccountsLoaded(true);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, [preferredAccountId]);

  useEffect(() => {
    if (
      !accountsLoaded ||
      !selectedAccountId ||
      !accounts.some((account) => account.id === selectedAccountId)
    ) {
      setForecast(null);
      setIsLoading(false);
      return undefined;
    }

    let isCurrent = true;
    setForecast(null);
    setError(null);
    setIsLoading(true);
    forecastService
      .getForecast(selectedAccountId)
      .then((data) => {
        if (isCurrent) setForecast(data);
      })
      .catch((requestError) => {
        if (!isCurrent) return;
        setForecast(null);
        if (requestError?.response?.status === 422) {
          setError("insufficient-history");
        } else if (isNotFoundError(requestError)) {
          setError("account-not-found");
          setSelectedAccountId("");
          accountService
            .getAccounts()
            .then((data) => setAccounts(getActiveAccounts(data)))
            .catch(() => {
              setAccountsError("No se pudieron actualizar las cuentas.");
            });
        } else {
          setError("request-failed");
        }
      })
      .finally(() => {
        if (isCurrent) setIsLoading(false);
      });

    return () => {
      isCurrent = false;
    };
  }, [accounts, accountsLoaded, selectedAccountId]);

  const chartData = useMemo(
    () =>
      (forecast?.monthly_forecasts || []).map((month) => ({
        ...month,
        monthLabel: formatMonth(month.month, { month: "short", year: "2-digit" }),
      })),
    [forecast],
  );

  function handleAccountChange(event) {
    setForecast(null);
    setError(null);
    setSelectedAccountId(event.target.value);
  }

  return (
    <section className="feature-page" aria-labelledby="forecast-title">
      <header className="page-heading">
        <div>
          <p className="eyebrow">Planificación</p>
          <h1 id="forecast-title">Previsiones</h1>
          <p>Consulta estimaciones basadas en el histórico de una cuenta.</p>
        </div>
      </header>

      <div className="surface-card forecast-selector">
        <label className="field" htmlFor="forecast-account">
          <span>Cuenta</span>
          <select
            disabled={accountsLoading || accounts.length === 0}
            id="forecast-account"
            onChange={handleAccountChange}
            value={selectedAccountId}
          >
            <option value="">Selecciona una cuenta</option>
            {accounts.length === 0 ? (
              <option value="">
                {accountsError ? "No se pudieron cargar las cuentas" : "Sin cuentas activas"}
              </option>
            ) : (
              accounts.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.name} · {account.bank_name || "Banco no indicado"} ·{" "}
                  {account.currency}
                </option>
              ))
            )}
          </select>
        </label>
      </div>

      {accountsError && (
        <p className="notice notice--error" role="alert">
          {accountsError}
        </p>
      )}
      {accountsLoading ? (
        <p className="loading-message" role="status">
          Cargando cuentas…
        </p>
      ) : accounts.length === 0 && !accountsError ? (
        <div className="empty-state">
          <h2>Necesitas al menos una cuenta activa para consultar previsiones.</h2>
          <Link className="button button--primary" to="/accounts">
            Ver cuentas
          </Link>
        </div>
      ) : null}

      {isLoading && (
        <p className="loading-message" role="status">
          Cargando previsión…
        </p>
      )}
      {error === "insufficient-history" && (
        <div className="empty-state" role="status">
          <h2>Todavía no podemos generar una previsión para esta cuenta.</h2>
          <p>
            Se necesitan al menos 24 meses completos de movimientos para realizar
            una estimación fiable.
          </p>
        </div>
      )}
      {error === "account-not-found" && (
        <p className="notice notice--error" role="alert">
          La cuenta seleccionada ya no está disponible.
        </p>
      )}
      {error === "request-failed" && (
        <p className="notice notice--error" role="alert">
          No se pudo cargar la previsión. Inténtalo de nuevo.
        </p>
      )}

      {forecast && (
        <>
          <section
            className="surface-card forecast-overview"
            aria-labelledby="forecast-account-title"
          >
            <div className="section-heading">
              <div>
                <h2 id="forecast-account-title">{forecast.account_name}</h2>
                <p>Previsión basada en tu histórico mensual</p>
              </div>
              <span className="status-pill status-pill--neutral">
                {forecast.currency}
              </span>
            </div>
            <div className="forecast-history">
              <p>
                <span>Saldo actual calculado</span>
                <strong>
                  {formatMoney(forecast.current_balance, forecast.currency)}
                </strong>
              </p>
              <p>
                <span>Histórico utilizado</span>
                <strong>
                  {forecast.history?.from_month && forecast.history?.through_month
                    ? `${formatMonth(forecast.history.from_month)} – ${formatMonth(
                        forecast.history.through_month,
                      )}`
                    : "Periodo no disponible"}
                </strong>
              </p>
              <p>
                <span>Meses históricos</span>
                <strong>{forecast.history?.months ?? "—"}</strong>
              </p>
            </div>
          </section>

          <section aria-labelledby="forecast-horizon-title">
            <div className="section-heading">
              <div>
                <h2 id="forecast-horizon-title">Resumen por horizonte</h2>
                <p>Estimaciones acumuladas desde el próximo mes.</p>
              </div>
            </div>
            <div className="horizon-grid">
              {[3, 6, 12].map((months) => {
                const summary = forecast.horizon_summary || [];
                const net = horizonValue(summary, months, "forecast_net_cashflow");
                return (
                  <article className="surface-card horizon-card" key={months}>
                    <h3>{months} meses</h3>
                    <dl>
                      <div>
                        <dt>Ingresos previstos</dt>
                        <dd>
                          {formatHorizonMoney(
                            summary, months, "forecast_income", forecast.currency,
                          )}
                        </dd>
                      </div>
                      <div>
                        <dt>Gastos previstos</dt>
                        <dd>
                          {formatHorizonMoney(
                            summary, months, "forecast_expenses", forecast.currency,
                          )}
                        </dd>
                      </div>
                      <div>
                        <dt>Flujo neto previsto</dt>
                        <dd className={`value-${valueTone(net)}`}>
                          {net == null
                            ? "—"
                            : formatMoney(net, forecast.currency)}
                        </dd>
                      </div>
                      <div>
                        <dt>Saldo proyectado</dt>
                        <dd className="horizon-card__balance">
                          {formatHorizonMoney(
                            summary, months, "projected_balance", forecast.currency,
                          )}
                        </dd>
                      </div>
                    </dl>
                  </article>
                );
              })}
            </div>
          </section>

          <section
            className="surface-card"
            aria-labelledby="forecast-chart-title"
          >
            <div className="section-heading section-heading--compact">
              <div>
                <h2 id="forecast-chart-title">Previsión mensual a 12 meses</h2>
                <p>Ingresos, gastos y saldo proyectado.</p>
              </div>
            </div>
            <div aria-hidden="true" className="forecast-chart">
              <ResponsiveContainer width="100%" height={320}>
                <LineChart
                  data={chartData}
                  margin={{ top: 16, right: 12, left: 4, bottom: 4 }}
                >
                  <CartesianGrid stroke="#dce3ee" strokeDasharray="4 4" />
                  <XAxis dataKey="monthLabel" minTickGap={18} />
                  <YAxis tickFormatter={formatCompact} width={54} />
                  <Tooltip
                    formatter={(value, name) => [
                      formatMoney(value, forecast.currency),
                      name,
                    ]}
                    labelFormatter={(label, payload) =>
                      payload?.[0]?.payload?.month
                        ? formatMonth(payload[0].payload.month)
                        : label
                    }
                  />
                  <Line
                    dataKey="forecast_income"
                    name="Ingresos previstos"
                    stroke="#16794a"
                    strokeWidth={2}
                    type="monotone"
                    dot={false}
                  />
                  <Line
                    dataKey="forecast_expenses"
                    name="Gastos previstos"
                    stroke="#a43c5b"
                    strokeWidth={2}
                    type="monotone"
                    dot={false}
                  />
                  <Line
                    dataKey="projected_balance"
                    name="Saldo proyectado"
                    stroke="#1649a8"
                    strokeWidth={3}
                    type="monotone"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <ul className="chart-text-legend" aria-label="Series del gráfico">
              <li><span className="legend-dot legend-dot--balance" />Saldo proyectado</li>
              <li><span className="legend-dot legend-dot--income" />Ingresos previstos</li>
              <li><span className="legend-dot legend-dot--expenses" />Gastos previstos</li>
            </ul>
          </section>

          <section
            className="surface-card"
            aria-labelledby="monthly-detail-title"
          >
            <div className="section-heading section-heading--compact">
              <div>
                <h2 id="monthly-detail-title">Detalle mensual</h2>
                <p>Valores previstos para cada mes.</p>
              </div>
            </div>
            <div className="forecast-table-wrap">
              <table className="forecast-table">
                <caption className="visually-hidden">
                  Previsión mensual de ingresos, gastos, flujo neto y saldo
                  proyectado
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Mes</th>
                    <th scope="col">Ingresos previstos</th>
                    <th scope="col">Gastos previstos</th>
                    <th scope="col">Flujo neto</th>
                    <th scope="col">Saldo proyectado</th>
                  </tr>
                </thead>
                <tbody>
                  {chartData.map((month) => (
                    <tr key={month.month}>
                      <th data-label="Mes" scope="row">
                        {formatMonth(month.month)}
                      </th>
                      <td data-label="Ingresos previstos">
                        {formatMoney(month.forecast_income, forecast.currency)}
                      </td>
                      <td data-label="Gastos previstos">
                        {formatMoney(month.forecast_expenses, forecast.currency)}
                      </td>
                      <td
                        className={`value-${valueTone(month.forecast_net_cashflow)}`}
                        data-label="Flujo neto"
                      >
                        {formatMoney(
                          month.forecast_net_cashflow,
                          forecast.currency,
                        )}
                      </td>
                      <td
                        className="forecast-table__balance"
                        data-label="Saldo proyectado"
                      >
                        {formatMoney(month.projected_balance, forecast.currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <p className="forecast-disclaimer" role="note">
            Las previsiones son estimaciones basadas en el histórico disponible y
            no garantizan resultados futuros.
          </p>
        </>
      )}
    </section>
  );
}