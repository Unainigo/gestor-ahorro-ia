import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { accountService } from "../services/accountService.js";
import {
  ACCOUNT_TYPE_LABELS,
  ACCOUNT_TYPES,
  CURRENCIES,
  formatMoney,
  isNotFoundError,
} from "../utils/finance.js";

const EMPTY_FORM = {
  name: "",
  bank_name: "",
  account_type: "checking",
  currency: "EUR",
  current_balance: "0",
};

function accountError(error, fallback) {
  return isNotFoundError(error)
    ? "La cuenta seleccionada ya no está disponible."
    : fallback;
}

export default function Accounts() {
  const [accounts, setAccounts] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);
  const [busyAccountId, setBusyAccountId] = useState(null);
  const [error, setError] = useState("");
  const [validationError, setValidationError] = useState("");
  const [notice, setNotice] = useState("");
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [editedName, setEditedName] = useState("");
  const [pendingDeleteId, setPendingDeleteId] = useState(null);

  const loadAccounts = useCallback(async (showLoading = true) => {
    if (showLoading) setIsLoading(true);
    setError("");
    try {
      const data = await accountService.getAccounts();
      setAccounts(data);
      return true;
    } catch {
      setError("No se pudieron cargar las cuentas. Inténtalo de nuevo.");
      return false;
    } finally {
      if (showLoading) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  function updateForm(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleCreate(event) {
    event.preventDefault();
    setValidationError("");
    setNotice("");

    const name = form.name.trim();
    const bankName = form.bank_name.trim();
    const initialBalance = form.current_balance.trim();
    const numericBalance = Number(initialBalance);
    if (!name || !bankName) {
      setValidationError("Indica el nombre y el banco de la cuenta.");
      return;
    }
    if (!ACCOUNT_TYPES.includes(form.account_type)) {
      setValidationError("Selecciona un tipo de cuenta válido.");
      return;
    }
    if (!CURRENCIES.includes(form.currency)) {
      setValidationError("Selecciona una moneda válida.");
      return;
    }
    if (initialBalance === "" || !Number.isFinite(numericBalance)) {
      setValidationError("El saldo inicial debe ser un número válido.");
      return;
    }

    setIsCreating(true);
    try {
      await accountService.createAccount({
        name,
        bank_name: bankName,
        account_type: form.account_type,
        currency: form.currency,
        current_balance: initialBalance,
      });
      setForm(EMPTY_FORM);
      setIsCreateOpen(false);
      setNotice("Cuenta creada correctamente.");
      await loadAccounts(false);
    } catch (requestError) {
      setError(
        accountError(
          requestError,
          "No se pudo crear la cuenta. Revisa los datos e inténtalo de nuevo.",
        ),
      );
    } finally {
      setIsCreating(false);
    }
  }

  function startEditing(account) {
    setEditingId(account.id);
    setEditedName(account.name);
    setValidationError("");
  }

  async function saveName(account) {
    const name = editedName.trim();
    if (!name) {
      setValidationError("El nombre de la cuenta es obligatorio.");
      return;
    }

    setBusyAccountId(account.id);
    setError("");
    setNotice("");
    setValidationError("");
    try {
      await accountService.updateAccount(account.id, { name });
      setEditingId(null);
      setNotice("Cuenta actualizada correctamente.");
      await loadAccounts(false);
    } catch (requestError) {
      setError(
        accountError(
          requestError,
          "No se pudo actualizar la cuenta. Inténtalo de nuevo.",
        ),
      );
    } finally {
      setBusyAccountId(null);
    }
  }

  async function toggleActive(account) {
    setBusyAccountId(account.id);
    setError("");
    setNotice("");
    try {
      await accountService.updateAccount(account.id, {
        is_active: !account.is_active,
      });
      setNotice(
        account.is_active
          ? "Cuenta desactivada correctamente."
          : "Cuenta activada correctamente.",
      );
      await loadAccounts(false);
    } catch (requestError) {
      setError(
        accountError(
          requestError,
          "No se pudo actualizar el estado de la cuenta.",
        ),
      );
    } finally {
      setBusyAccountId(null);
    }
  }

  async function deleteAccount(account) {
    setBusyAccountId(account.id);
    setError("");
    setNotice("");
    try {
      await accountService.deleteAccount(account.id);
      setPendingDeleteId(null);
      setNotice("Cuenta eliminada correctamente.");
      await loadAccounts(false);
    } catch (requestError) {
      setError(
        accountError(
          requestError,
          "No se pudo eliminar la cuenta. Inténtalo de nuevo.",
        ),
      );
    } finally {
      setBusyAccountId(null);
    }
  }

  return (
    <section className="feature-page" aria-labelledby="accounts-title">
      <header className="page-heading">
        <div>
          <p className="eyebrow">Gestión financiera</p>
          <h1 id="accounts-title">Cuentas</h1>
          <p>Consulta tus cuentas y administra su disponibilidad.</p>
        </div>
        <button
          className="button button--primary page-heading__action"
          type="button"
          onClick={() => {
            setIsCreateOpen((open) => !open);
            setError("");
            setValidationError("");
          }}
        >
          {isCreateOpen ? "Cerrar formulario" : "Crear cuenta"}
        </button>
      </header>

      {notice && (
        <p className="notice notice--success" role="status" aria-live="polite">
          {notice}
        </p>
      )}
      {error && (
        <p className="notice notice--error" role="alert">
          {error}
        </p>
      )}

      {isCreateOpen && (
        <form className="surface-card form-stack account-form" onSubmit={handleCreate}>
          <h2>Nueva cuenta</h2>
          <div className="form-grid">
            <label className="field">
              <span>Nombre de la cuenta</span>
              <input
                autoComplete="off"
                maxLength={100}
                name="name"
                onChange={updateForm}
                required
                value={form.name}
              />
            </label>
            <label className="field">
              <span>Banco</span>
              <input
                autoComplete="organization"
                name="bank_name"
                onChange={updateForm}
                required
                value={form.bank_name}
              />
            </label>
            <label className="field">
              <span>Tipo de cuenta</span>
              <select
                name="account_type"
                onChange={updateForm}
                value={form.account_type}
              >
                {ACCOUNT_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {ACCOUNT_TYPE_LABELS[type]}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Moneda</span>
              <select
                name="currency"
                onChange={updateForm}
                value={form.currency}
              >
                {CURRENCIES.map((currency) => (
                  <option key={currency} value={currency}>
                    {currency}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Saldo inicial</span>
              <input
                inputMode="decimal"
                name="current_balance"
                onChange={updateForm}
                required
                step="0.01"
                type="number"
                value={form.current_balance}
              />
            </label>
          </div>
          {validationError && (
            <p className="field-error" role="alert">
              {validationError}
            </p>
          )}
          <div className="form-actions">
            <button
              className="button button--quiet"
              onClick={() => setIsCreateOpen(false)}
              type="button"
            >
              Cancelar
            </button>
            <button
              className="button button--primary"
              disabled={isCreating}
              type="submit"
            >
              {isCreating ? "Guardando…" : "Guardar cuenta"}
            </button>
          </div>
        </form>
      )}

      {isLoading ? (
        <p className="loading-message" role="status">
          Cargando cuentas…
        </p>
      ) : accounts.length === 0 ? (
        <div className="empty-state">
          <h2>Aún no tienes cuentas</h2>
          <p>Crea una cuenta para empezar a organizar tus movimientos.</p>
        </div>
      ) : (
        <div className="account-grid">
          {accounts.map((account) => {
            const isBusy = busyAccountId === account.id;
            return (
              <article className="surface-card account-card" key={account.id}>
                <div className="account-card__heading">
                  {editingId === account.id ? (
                    <form
                      className="inline-edit"
                      onSubmit={(event) => {
                        event.preventDefault();
                        saveName(account);
                      }}
                    >
                      <label className="field">
                        <span>Nombre de la cuenta</span>
                        <input
                          autoFocus
                          maxLength={100}
                          onChange={(event) => setEditedName(event.target.value)}
                          value={editedName}
                        />
                      </label>
                      {validationError && (
                        <p className="field-error" role="alert">
                          {validationError}
                        </p>
                      )}
                      <button
                        className="button button--primary"
                        disabled={isBusy}
                        type="submit"
                      >
                        Guardar
                      </button>
                      <button
                        className="button button--quiet"
                        onClick={() => setEditingId(null)}
                        type="button"
                      >
                        Cancelar
                      </button>
                    </form>
                  ) : (
                    <>
                      <h2>{account.name}</h2>
                      <span
                        className={`status-pill ${
                          account.is_active
                            ? "status-pill--active"
                            : "status-pill--inactive"
                        }`}
                      >
                        {account.is_active ? "Activa" : "Inactiva"}
                      </span>
                    </>
                  )}
                </div>

                <dl className="account-details">
                  <div>
                    <dt>Banco</dt>
                    <dd>{account.bank_name || "No indicado"}</dd>
                  </div>
                  <div>
                    <dt>Tipo de cuenta</dt>
                    <dd>
                      {ACCOUNT_TYPE_LABELS[account.account_type] ||
                        "Tipo de cuenta"}
                    </dd>
                  </div>
                  <div>
                    <dt>Moneda</dt>
                    <dd>{account.currency}</dd>
                  </div>
                  <div className="account-balance">
                    <dt>Saldo actual calculado</dt>
                    <dd>{formatMoney(account.current_balance, account.currency)}</dd>
                    <small>Se actualiza con los movimientos de esta cuenta.</small>
                  </div>
                </dl>

                <div className="account-actions">
                  <Link
                    className="button button--quiet"
                    to={`/transactions/${account.id}`}
                  >
                    Ver movimientos
                  </Link>
                  {editingId !== account.id && (
                    <button
                      className="button button--quiet"
                      disabled={isBusy}
                      onClick={() => startEditing(account)}
                      type="button"
                    >
                      Editar nombre
                    </button>
                  )}
                  <button
                    className="button button--quiet"
                    disabled={isBusy}
                    onClick={() => toggleActive(account)}
                    type="button"
                  >
                    {account.is_active ? "Desactivar" : "Activar"}
                  </button>
                  <button
                    className="button button--danger"
                    disabled={isBusy}
                    onClick={() => {
                      setPendingDeleteId(account.id);
                      setError("");
                      setNotice("");
                    }}
                    type="button"
                  >
                    Eliminar
                  </button>
                </div>

                {pendingDeleteId === account.id && (
                  <div
                    className="confirmation-panel"
                    role="group"
                    aria-label={`Confirmar eliminación de ${account.name}`}
                  >
                    <p>
                      La cuenta dejará de estar disponible en la aplicación.
                      Esta acción no elimina físicamente el histórico almacenado.
                    </p>
                    <div className="form-actions">
                      <button
                        className="button button--quiet"
                        disabled={isBusy}
                        onClick={() => setPendingDeleteId(null)}
                        type="button"
                      >
                        Cancelar
                      </button>
                      <button
                        className="button button--danger"
                        disabled={isBusy}
                        onClick={() => deleteAccount(account)}
                        type="button"
                      >
                        {isBusy ? "Eliminando…" : "Confirmar eliminación"}
                      </button>
                    </div>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
