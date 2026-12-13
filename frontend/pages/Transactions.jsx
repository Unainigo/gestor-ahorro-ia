import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { accountService } from "../services/accountService.js";
import { categoryService } from "../services/categoryService.js";
import { importService } from "../services/importService.js";
import { transactionService } from "../services/transactionService.js";
import {
  formatDate,
  formatMoney,
  getLatestClassification,
  getSafeFileName,
  isImportedTransaction,
  isNotFoundError,
} from "../utils/finance.js";

function getToday() {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${now.getFullYear()}-${month}-${day}`;
}

const EMPTY_MOVEMENT_FORM = {
  transaction_date: getToday(),
  description: "",
  amount: "",
  movement_type: "",
  notes: "",
};

const ALLOWED_FILE_TYPES = /\.(csv|xls|xlsx)$/i;

function friendlyMovementError(
  error,
  fallback,
  notFoundMessage = "El recurso seleccionado ya no está disponible.",
) {
  return isNotFoundError(error)
    ? notFoundMessage
    : fallback;
}

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} bytes`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function categoryDisplay(transaction, categoriesById) {
  if (!transaction.category_id) return "Sin categorizar";
  return categoriesById.get(transaction.category_id)?.name || "Sin categorizar";
}

function hasPendingReview(transaction) {
  if (!transaction.category_id) return false;
  return (
    getLatestClassification(transaction.classifications)?.review_status ===
    "PENDING_REVIEW"
  );
}

function MovementForm({
  account,
  form,
  error,
  isImporting,
  isSaving,
  onChange,
  onClose,
  onSubmit,
}) {
  return (
    <form className="surface-card form-stack movement-form" onSubmit={onSubmit}>
      <div>
        <h2>Nuevo movimiento</h2>
        <p>
          Cuenta: {account.name} · {account.bank_name || "Banco no indicado"} ·{" "}
          {account.currency}
        </p>
        <p>La moneda se toma de la cuenta seleccionada.</p>
      </div>
      <div className="form-grid">
        <label className="field">
          <span>Fecha</span>
          <input
            disabled={isImporting || isSaving}
            name="transaction_date"
            onChange={onChange}
            required
            type="date"
            value={form.transaction_date}
          />
        </label>
        <label className="field">
          <span>Descripción</span>
          <input
            disabled={isImporting || isSaving}
            maxLength={500}
            name="description"
            onChange={onChange}
            required
            value={form.description}
          />
        </label>
        <label className="field">
          <span>Importe</span>
          <input
            disabled={isImporting || isSaving}
            inputMode="decimal"
            min="0.01"
            name="amount"
            onChange={onChange}
            required
            step="0.01"
            type="number"
            value={form.amount}
          />
        </label>
        <label className="field">
          <span>Tipo</span>
          <select
            disabled={isImporting || isSaving}
            name="movement_type"
            onChange={onChange}
            required
            value={form.movement_type}
          >
            <option value="">Selecciona ingreso o gasto</option>
            <option value="expense">Gasto</option>
            <option value="income">Ingreso</option>
          </select>
        </label>
        <label className="field form-grid__wide">
          <span>Notas (opcional)</span>
          <textarea
            disabled={isImporting || isSaving}
            maxLength={1000}
            name="notes"
            onChange={onChange}
            rows={3}
            value={form.notes}
          />
        </label>
      </div>
      {error && (
        <p className="field-error" role="alert">
          {error}
        </p>
      )}
      <div className="form-actions">
        <button
          className="button button--quiet"
          disabled={isSaving || isImporting}
          onClick={() => {
            if (!isImporting) onClose();
          }}
          type="button"
        >
          Cancelar
        </button>
        <button
          className="button button--primary"
          disabled={isSaving || isImporting}
          type="submit"
        >
          {isSaving ? "Guardando…" : "Guardar movimiento"}
        </button>
      </div>
    </form>
  );
}

function ImportStatementPanel({
  account,
  error,
  file,
  isDragging,
  isImporting,
  result,
  onDrop,
  onDragEnter,
  onDragLeave,
  onDragOver,
  onFileChange,
  onImport,
  onRemoveFile,
}) {
  return (
    <details className="surface-card import-panel">
      <summary>Importar extracto</summary>
      <div className="import-panel__content">
        {!account?.is_active ? (
          <p className="notice notice--info">
            Selecciona una cuenta activa para importar un extracto.
          </p>
        ) : (
          <>
            <p>
              Cuenta destino: <strong>{account.name}</strong> ·{" "}
              {account.bank_name || "Banco no indicado"} · {account.currency}
            </p>
            <div
              aria-describedby="import-drop-zone-status"
              aria-disabled={isImporting}
              className={`drop-zone${isDragging ? " drop-zone--active" : ""}${
                isImporting ? " drop-zone--disabled" : ""
              }`}
              role="group"
              aria-label="Zona de selección de archivo"
              onDragEnter={onDragEnter}
              onDragLeave={onDragLeave}
              onDragOver={onDragOver}
              onDrop={onDrop}
            >
              <p id="import-drop-zone-status" role="status" aria-live="polite">
                {isImporting
                  ? "La selección y el arrastre están deshabilitados durante la importación."
                  : "Arrastra aquí un archivo CSV, XLS o XLSX."}
              </p>
              <label
                aria-disabled={isImporting}
                className={`button button--quiet file-picker${
                  isImporting ? " file-picker--disabled" : ""
                }`}
              >
                Seleccionar archivo
                <input
                  accept=".csv,.xls,.xlsx"
                  aria-disabled={isImporting}
                  disabled={isImporting}
                  onChange={onFileChange}
                  type="file"
                />
              </label>
            </div>
            {file && (
              <div className="selected-file">
                <p>
                  <strong>
                    {getSafeFileName(file.name) || "Archivo seleccionado"}
                  </strong>
                  <span>{formatFileSize(file.size)}</span>
                </p>
                <button
                  className="button button--quiet"
                  disabled={isImporting}
                  onClick={onRemoveFile}
                  type="button"
                >
                  Quitar archivo
                </button>
              </div>
            )}
            {error && (
              <p className="notice notice--error" role="alert">
                {error}
              </p>
            )}
            <button
              className="button button--primary import-submit"
              disabled={!file || isImporting}
              onClick={onImport}
              type="button"
            >
              {isImporting ? "Importando movimientos…" : "Importar movimientos"}
            </button>
            {result && (
              <div className="import-result" role="status" aria-live="polite">
                <h3>Importación completada</h3>
                <dl>
                  <div>
                    <dt>Filas procesadas</dt>
                    <dd>{result.total_rows}</dd>
                  </div>
                  <div>
                    <dt>Movimientos importados</dt>
                    <dd>{result.imported_rows}</dd>
                  </div>
                  <div>
                    <dt>Filas no importadas</dt>
                    <dd>{result.not_imported_rows}</dd>
                  </div>
                  <div>
                    <dt>Errores informados</dt>
                    <dd>{result.failed_rows}</dd>
                  </div>
                </dl>
              </div>
            )}
          </>
        )}
      </div>
    </details>
  );
}

function TransactionCard({
  account,
  categories,
  categoriesById,
  categoryEditingId,
  categoryEditId,
  editingId,
  editForm,
  isImporting,
  isBusy,
  onCancelEdit,
  onCancelCategoryEdit,
  onChangeEdit,
  onChangeCategory,
  onDelete,
  onEdit,
  onEditCategory,
  onSaveEdit,
  onSaveCategory,
  pendingDeleteId,
  transaction,
}) {
  const isImported = isImportedTransaction(transaction);
  const isEditing = editingId === transaction.id;
  const isPendingDelete = pendingDeleteId === transaction.id;
  const typeLabel = transaction.is_income ? "Ingreso" : "Gasto";
  const amountClass = transaction.is_income
    ? "transaction-amount transaction-amount--income"
    : "transaction-amount transaction-amount--expense";
  const category = categoryDisplay(transaction, categoriesById);

  return (
    <article className="surface-card transaction-card">
      <div className="transaction-card__top">
        <div>
          <p className="transaction-date">{formatDate(transaction.transaction_date)}</p>
          <h2>{transaction.description}</h2>
        </div>
        <p className={amountClass}>
          <span aria-hidden="true">{transaction.is_income ? "+" : "−"}</span>
          {formatMoney(
            Math.abs(Number(transaction.amount)),
            transaction.currency || account.currency,
          )}
        </p>
      </div>

      <div className="transaction-tags">
        <span
          className={`status-pill ${
            transaction.is_income ? "status-pill--active" : "status-pill--expense"
          }`}
        >
          {typeLabel}
        </span>
        <span className="status-pill status-pill--neutral">
          {isImported ? "Importado" : "Manual"}
        </span>
      </div>

      <dl className="transaction-details">
        <div>
          <dt>Categoría</dt>
          <dd>{category}</dd>
        </div>
        <div>
          <dt>Notas</dt>
          <dd>{transaction.notes || "Sin notas"}</dd>
        </div>
        <div>
          <dt>Cuenta</dt>
          <dd>{account.name} · {account.currency}</dd>
        </div>
      </dl>
      {hasPendingReview(transaction) && (
        <p className="review-notice">Clasificación pendiente de revisión</p>
      )}

      {isEditing ? (
        <form
          className="transaction-edit form-stack"
          onSubmit={(event) => {
            event.preventDefault();
            if (isImporting) return;
            onSaveEdit(transaction);
          }}
        >
          {isImported ? (
            <label className="field">
              <span>Notas</span>
              <textarea
                disabled={isImporting || isBusy}
                maxLength={1000}
                name="notes"
                onChange={onChangeEdit}
                rows={3}
                value={editForm.notes}
              />
            </label>
          ) : (
            <div className="form-grid">
              <label className="field">
                <span>Fecha</span>
                <input
                  disabled={isImporting || isBusy}
                  name="transaction_date"
                  onChange={onChangeEdit}
                  required
                  type="date"
                  value={editForm.transaction_date}
                />
              </label>
              <label className="field">
                <span>Descripción</span>
                <input
                  disabled={isImporting || isBusy}
                  maxLength={500}
                  name="description"
                  onChange={onChangeEdit}
                  required
                  value={editForm.description}
                />
              </label>
              <label className="field">
                <span>Importe</span>
                <input
                  disabled={isImporting || isBusy}
                  min="0.01"
                  name="amount"
                  onChange={onChangeEdit}
                  required
                  step="0.01"
                  type="number"
                  value={editForm.amount}
                />
              </label>
              <label className="field">
                <span>Tipo</span>
                <select
                  disabled={isImporting || isBusy}
                  name="movement_type"
                  onChange={onChangeEdit}
                  required
                  value={editForm.movement_type}
                >
                  <option value="expense">Gasto</option>
                  <option value="income">Ingreso</option>
                </select>
              </label>
              <label className="field form-grid__wide">
                <span>Notas (opcional)</span>
                <textarea
                  disabled={isImporting || isBusy}
                  maxLength={1000}
                  name="notes"
                  onChange={onChangeEdit}
                  rows={3}
                  value={editForm.notes}
                />
              </label>
            </div>
          )}
          <div className="form-actions">
            <button
              className="button button--quiet"
              disabled={isBusy || isImporting}
              onClick={onCancelEdit}
              type="button"
            >
              Cancelar
            </button>
            <button
              className="button button--primary"
              disabled={isBusy || isImporting}
              type="submit"
            >
              {isBusy ? "Guardando…" : "Guardar cambios"}
            </button>
          </div>
        </form>
      ) : (
        <div className="transaction-actions">
          <button
            className="button button--quiet"
            disabled={isBusy || isImporting}
            onClick={() => onEdit(transaction)}
            type="button"
          >
            {isImported ? "Editar notas" : "Editar"}
          </button>
          {!isImported && (
            <button
              className="button button--danger"
              disabled={isBusy || isImporting}
              onClick={() => onDelete(transaction)}
              type="button"
            >
              Eliminar
            </button>
          )}
        </div>
      )}

      {isPendingDelete && !isImported && (
        <div
          className="confirmation-panel"
          role="group"
          aria-label={`Confirmar eliminación de ${transaction.description}`}
        >
          <p>¿Quieres eliminar este movimiento? Su efecto se revertirá en el saldo.</p>
          <div className="form-actions">
            <button
              className="button button--quiet"
              disabled={isBusy || isImporting}
              onClick={onCancelEdit}
              type="button"
            >
              Cancelar
            </button>
            <button
              className="button button--danger"
              disabled={isBusy || isImporting}
              onClick={() => onDelete(transaction, true)}
              type="button"
            >
              {isBusy ? "Eliminando…" : "Confirmar eliminación"}
            </button>
          </div>
        </div>
      )}
      {categoryEditingId === transaction.id ? (
        <div className="transaction-edit form-stack">
          <label className="field">
            <span>Nueva categoría</span>
            <select
              disabled={isImporting || isBusy}
              name="category_id"
              onChange={onChangeCategory}
              value={categoryEditId}
            >
              {categories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </select>
          </label>
          <div className="form-actions">
            <button
              className="button button--quiet"
              disabled={isBusy || isImporting}
              onClick={onCancelCategoryEdit}
              type="button"
            >
              Cancelar
            </button>
            <button
              className="button button--primary"
              disabled={isBusy || isImporting}
              onClick={() => onSaveCategory(transaction)}
              type="button"
            >
              {isBusy ? "Guardando…" : "Guardar categoría"}
            </button>
          </div>
        </div>
      ) : (
        <div className="transaction-actions">
          <button
            className="button button--quiet"
            disabled={isBusy || isImporting}
            onClick={() => onEditCategory(transaction)}
            type="button"
          >
            Cambiar categoría
          </button>
        </div>
      )}
    </article>
  );
}

export default function Transactions() {
  const { accountId } = useParams();
  const navigate = useNavigate();
  const [accounts, setAccounts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [isLoadingReferences, setIsLoadingReferences] = useState(true);
  const [referenceError, setReferenceError] = useState("");
  const [transactions, setTransactions] = useState([]);
  const [isLoadingTransactions, setIsLoadingTransactions] = useState(false);
  const [transactionsError, setTransactionsError] = useState("");
  const [notice, setNotice] = useState("");
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState(EMPTY_MOVEMENT_FORM);
  const [createError, setCreateError] = useState("");
  const [isCreating, setIsCreating] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState(null);
  const [editError, setEditError] = useState("");
  const [categoryEditingId, setCategoryEditingId] = useState(null);
  const [categoryEditId, setCategoryEditId] = useState("");
  const [busyTransactionId, setBusyTransactionId] = useState(null);
  const [pendingDeleteId, setPendingDeleteId] = useState(null);
  const [file, setFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isImporting, setIsImporting] = useState(false);
  const [importError, setImportError] = useState("");
  const [importResult, setImportResult] = useState(null);

  const selectedAccount = accounts.find((account) => account.id === accountId);
  const categoriesById = useMemo(
    () => new Map(categories.map((category) => [category.id, category])),
    [categories],
  );
  const sortedTransactions = useMemo(
    () =>
      [...transactions].sort((left, right) =>
        right.transaction_date.localeCompare(left.transaction_date),
      ),
    [transactions],
  );

  const loadReferences = useCallback(async () => {
    setIsLoadingReferences(true);
    setReferenceError("");
    try {
      const [accountData, categoryData] = await Promise.all([
        accountService.getAccounts(),
        categoryService.getCategories(),
      ]);
      setAccounts(accountData);
      setCategories(categoryData);
    } catch {
      setReferenceError(
        "No se pudieron cargar las cuentas y categorías. Inténtalo de nuevo.",
      );
    } finally {
      setIsLoadingReferences(false);
    }
  }, []);

  const refreshAccounts = useCallback(async () => {
    try {
      setAccounts(await accountService.getAccounts());
    } catch {
      setReferenceError("No se pudieron actualizar las cuentas.");
    }
  }, []);

  const refreshTransactions = useCallback(async () => {
    if (!accountId) return;
    setTransactionsError("");
    setIsLoadingTransactions(true);
    try {
      setTransactions(await transactionService.getTransactions(accountId));
    } catch (error) {
      setTransactions([]);
      setTransactionsError(
        friendlyMovementError(
          error,
          "No se pudieron cargar los movimientos. Inténtalo de nuevo.",
          "La cuenta seleccionada ya no está disponible.",
        ),
      );
    } finally {
      setIsLoadingTransactions(false);
    }
  }, [accountId]);

  useEffect(() => {
    loadReferences();
  }, [loadReferences]);

  useEffect(() => {
    if (isLoadingReferences) return;
    if (!accountId) {
      setTransactions([]);
      setTransactionsError("");
      return;
    }
    if (!selectedAccount) {
      setNotice("La cuenta seleccionada ya no está disponible.");
      navigate("/transactions", { replace: true });
    }
  }, [accountId, isLoadingReferences, navigate, selectedAccount]);

  useEffect(() => {
    if (!isLoadingReferences && selectedAccount) refreshTransactions();
  }, [isLoadingReferences, refreshTransactions, selectedAccount]);

  async function refreshAfterChange() {
    await Promise.all([refreshTransactions(), refreshAccounts()]);
  }

  function handleAccountChange(event) {
    if (isImporting) {
      event.preventDefault();
      return;
    }
    const value = event.target.value;
    setNotice("");
    setImportResult(null);
    navigate(value ? `/transactions/${value}` : "/transactions");
  }

  function updateCreateForm(event) {
    if (isImporting) return;
    const { name, value } = event.target;
    setCreateForm((current) => ({ ...current, [name]: value }));
  }

  async function handleCreateTransaction(event) {
    if (isImporting) {
      event.preventDefault();
      return;
    }
    event.preventDefault();
    setCreateError("");
    setNotice("");
    const amount = Number(createForm.amount);
    if (!selectedAccount?.is_active) {
      setCreateError("Selecciona una cuenta activa.");
      return;
    }
    if (!createForm.transaction_date || !createForm.description.trim()) {
      setCreateError("Indica una fecha y una descripción.");
      return;
    }
    if (!Number.isFinite(amount) || amount <= 0) {
      setCreateError("El importe debe ser un número mayor que cero.");
      return;
    }
    if (!["expense", "income"].includes(createForm.movement_type)) {
      setCreateError("Selecciona si es un ingreso o un gasto.");
      return;
    }

    setIsCreating(true);
    try {
      await transactionService.createTransaction({
        account_id: selectedAccount.id,
        transaction_date: createForm.transaction_date,
        description: createForm.description.trim(),
        amount: createForm.amount,
        currency: selectedAccount.currency,
        is_income: createForm.movement_type === "income",
        notes: createForm.notes.trim() || null,
      });
      setCreateForm(EMPTY_MOVEMENT_FORM);
      setIsCreateOpen(false);
      setNotice("Movimiento creado correctamente.");
      await refreshAfterChange();
    } catch (error) {
      setCreateError(
        friendlyMovementError(
          error,
          "No se pudo crear el movimiento. Revisa los datos e inténtalo de nuevo.",
          "La cuenta seleccionada ya no está disponible.",
        ),
      );
    } finally {
      setIsCreating(false);
    }
  }

  function startEditing(transaction) {
    if (isImporting) return;
    setEditingId(transaction.id);
    setPendingDeleteId(null);
    setCategoryEditingId(null);
    setEditError("");
    setEditForm({
      transaction_date: transaction.transaction_date,
      description: transaction.description,
      amount: String(transaction.amount),
      movement_type: transaction.is_income ? "income" : "expense",
      notes: transaction.notes || "",
    });
  }

  function startCategoryEditing(transaction) {
    if (isImporting) return;
    setCategoryEditingId(transaction.id);
    setCategoryEditId(transaction.category_id || "");
    setEditingId(null);
    setPendingDeleteId(null);
    setEditError("");
  }

  function cancelCategoryEditing() {
    if (isImporting) return;
    setCategoryEditingId(null);
    setCategoryEditId("");
  }

  function updateCategoryEdit(event) {
    setCategoryEditId(event.target.value);
  }

  async function saveCategory(transaction) {
    if (isImporting || !categoryEditId) return;
    setEditError("");
    setNotice("");
    setBusyTransactionId(transaction.id);
    try {
      await transactionService.correctTransactionCategory(
        transaction.id,
        categoryEditId,
      );
      setCategoryEditingId(null);
      setCategoryEditId("");
      setNotice("Categoría corregida correctamente.");
      await refreshAfterChange();
    } catch (error) {
      setEditError(
        friendlyMovementError(
          error,
          "No se pudo corregir la categoría. Inténtalo de nuevo.",
          "El movimiento ya no está disponible.",
        ),
      );
    } finally {
      setBusyTransactionId(null);
    }
  }

  function updateEditForm(event) {
    if (isImporting) return;
    const { name, value } = event.target;
    setEditForm((current) => ({ ...current, [name]: value }));
  }

  async function saveTransaction(transaction) {
    if (isImporting) return;
    setEditError("");
    setNotice("");
    const isImported = isImportedTransaction(transaction);
    let payload;
    if (isImported) {
      payload = { notes: editForm.notes.trim() || null };
    } else {
      const amount = Number(editForm.amount);
      if (!editForm.transaction_date || !editForm.description.trim()) {
        setEditError("Indica una fecha y una descripción.");
        return;
      }
      if (!Number.isFinite(amount) || amount <= 0) {
        setEditError("El importe debe ser un número mayor que cero.");
        return;
      }
      payload = {
        transaction_date: editForm.transaction_date,
        description: editForm.description.trim(),
        amount: editForm.amount,
        is_income: editForm.movement_type === "income",
        notes: editForm.notes.trim() || null,
      };
    }

    setBusyTransactionId(transaction.id);
    try {
      await transactionService.updateTransaction(transaction.id, payload);
      setEditingId(null);
      setEditForm(null);
      setNotice(
        isImported
          ? "Notas actualizadas correctamente."
          : "Movimiento actualizado correctamente.",
      );
      await refreshAfterChange();
    } catch (error) {
      setEditError(
        friendlyMovementError(
          error,
          "No se pudo actualizar el movimiento. Inténtalo de nuevo.",
          "El movimiento ya no está disponible.",
        ),
      );
    } finally {
      setBusyTransactionId(null);
    }
  }

  async function deleteTransaction(transaction, confirm = false) {
    if (isImporting) return;
    if (isImportedTransaction(transaction)) {
      setPendingDeleteId(null);
      setNotice(
        "Los movimientos importados no pueden eliminarse desde la aplicación.",
      );
      return;
    }

    if (!confirm) {
      setPendingDeleteId(transaction.id);
      setEditingId(null);
      return;
    }

    setBusyTransactionId(transaction.id);
    setNotice("");
    try {
      await transactionService.deleteTransaction(transaction.id);
      setPendingDeleteId(null);
      setNotice("Movimiento eliminado correctamente.");
      await refreshAfterChange();
    } catch (error) {
      setTransactionsError(
        friendlyMovementError(
          error,
          "No se pudo eliminar el movimiento. Inténtalo de nuevo.",
          "El movimiento ya no está disponible.",
        ),
      );
    } finally {
      setBusyTransactionId(null);
    }
  }

  function acceptFile(files) {
    if (isImporting) return;
    setImportError("");
    setImportResult(null);
    if (files.length !== 1) {
      setFile(null);
      setImportError("Selecciona un único archivo.");
      return;
    }
    if (!ALLOWED_FILE_TYPES.test(files[0].name)) {
      setFile(null);
      setImportError("Formato no compatible. Utiliza CSV, XLS o XLSX.");
      return;
    }
    setFile(files[0]);
  }

  function handleFileChange(event) {
    if (isImporting) return;
    acceptFile(Array.from(event.target.files || []));
    event.target.value = "";
  }

  function handleDrop(event) {
    event.preventDefault();
    setIsDragging(false);
    if (isImporting) return;
    acceptFile(Array.from(event.dataTransfer.files || []));
  }

  function handleDragOver(event) {
    event.preventDefault();
    if (isImporting) {
      setIsDragging(false);
      return;
    }
    setIsDragging(true);
  }

  function handleDragEnter(event) {
    event.preventDefault();
    if (isImporting) {
      setIsDragging(false);
      return;
    }
    setIsDragging(true);
  }

  function handleDragLeave(event) {
    if (isImporting) {
      setIsDragging(false);
      return;
    }
    if (!event.currentTarget.contains(event.relatedTarget)) {
      setIsDragging(false);
    }
  }

  async function handleImport() {
    if (!selectedAccount?.is_active || !file || isImporting) return;
    setIsDragging(false);
    setIsImporting(true);
    setImportError("");
    setImportResult(null);
    setNotice("");
    try {
      const result = await importService.importStatement(
        selectedAccount.id,
        file,
      );
      setImportResult({
        ...result,
        not_imported_rows: Math.max(
          result.total_rows - result.imported_rows,
          0,
        ),
      });
      setFile(null);
      setNotice("El extracto se importó correctamente.");
      await refreshAfterChange();
    } catch (error) {
      setImportError(
        error?.response?.status === 404
          ? "La cuenta seleccionada ya no está disponible."
          : error?.response?.status === 400
            ? "Formato no compatible. Utiliza CSV, XLS o XLSX."
            : "No se ha podido importar el extracto. Comprueba el archivo e inténtalo de nuevo.",
      );
    } finally {
      setIsImporting(false);
    }
  }

  function toggleCreateForm() {
    if (isImporting) return;
    setIsCreateOpen((open) => !open);
    setCreateError("");
  }

  function closeCreateForm() {
    if (isImporting) return;
    setIsCreateOpen(false);
  }

  function cancelTransactionEdit() {
    if (isImporting) return;
    setEditingId(null);
    setPendingDeleteId(null);
    setCategoryEditingId(null);
    setCategoryEditId("");
    setEditForm(null);
    setEditError("");
  }

  function removeSelectedFile() {
    if (isImporting) return;
    setFile(null);
    setImportError("");
    setImportResult(null);
  }

  return (
    <section className="feature-page" aria-labelledby="transactions-title">
      <header className="page-heading">
        <div>
          <p className="eyebrow">Actividad de tus cuentas</p>
          <h1 id="transactions-title">Movimientos</h1>
          <p>Consulta, registra e importa movimientos de tus cuentas.</p>
        </div>
      </header>

      {notice && (
        <p className="notice notice--success" role="status" aria-live="polite">
          {notice}
        </p>
      )}
      {referenceError && (
        <p className="notice notice--error" role="alert">
          {referenceError}
        </p>
      )}
      {isLoadingReferences ? (
        <p className="loading-message" role="status">
          Cargando cuentas…
        </p>
      ) : accounts.length === 0 ? (
        <div className="empty-state">
          <h2>No tienes cuentas disponibles</h2>
          <p>Crea una cuenta antes de registrar o consultar movimientos.</p>
          <Link className="button button--primary" to="/accounts">
            Ir a Cuentas
          </Link>
        </div>
      ) : (
        <>
          <div className="surface-card account-selector">
            <label className="field" htmlFor="movement-account">
              <span>Cuenta</span>
              <select
                disabled={isImporting}
                id="movement-account"
                onChange={handleAccountChange}
                value={accountId || ""}
              >
                <option value="">Selecciona una cuenta</option>
                {accounts.map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.name} · {account.bank_name || "Banco no indicado"} ·{" "}
                    {account.currency}
                    {account.is_active ? "" : " · Inactiva"}
                  </option>
                ))}
              </select>
            </label>
            {selectedAccount && (
              <p className="account-selector__balance">
                Saldo actual calculado:{" "}
                <strong>
                  {formatMoney(
                    selectedAccount.current_balance,
                    selectedAccount.currency,
                  )}
                </strong>
              </p>
            )}
          </div>

          {!accountId ? (
            <div className="empty-state">
              <h2>Selecciona una cuenta</h2>
              <p>Elige una cuenta para consultar sus movimientos.</p>
            </div>
          ) : selectedAccount ? (
            <>
              {!selectedAccount.is_active && (
                <p className="notice notice--info">
                  Esta cuenta está inactiva. Puedes consultar su histórico, pero no
                  crear movimientos ni importar extractos.
                </p>
              )}
              {selectedAccount.is_active && (
                <div className="page-toolbar">
                  <button
                    className="button button--primary"
                    disabled={isImporting}
                    onClick={toggleCreateForm}
                    type="button"
                  >
                    {isCreateOpen ? "Cerrar formulario" : "Añadir movimiento"}
                  </button>
                </div>
              )}

              {isCreateOpen && selectedAccount.is_active && (
                <MovementForm
                  account={selectedAccount}
                  error={createError}
                  form={createForm}
                  isImporting={isImporting}
                  isSaving={isCreating}
                  onChange={updateCreateForm}
                  onClose={closeCreateForm}
                  onSubmit={handleCreateTransaction}
                />
              )}

              <ImportStatementPanel
                account={selectedAccount}
                error={importError}
                file={file}
                isDragging={isDragging}
                isImporting={isImporting}
                onDrop={handleDrop}
                onDragEnter={handleDragEnter}
                onDragLeave={handleDragLeave}
                onDragOver={handleDragOver}
                onFileChange={handleFileChange}
                onImport={handleImport}
                onRemoveFile={removeSelectedFile}
                result={importResult}
              />

              {transactionsError && (
                <p className="notice notice--error" role="alert">
                  {transactionsError}
                </p>
              )}
              {editError && (
                <p className="notice notice--error" role="alert">
                  {editError}
                </p>
              )}
              {isLoadingTransactions ? (
                <p className="loading-message" role="status">
                  Cargando movimientos…
                </p>
              ) : transactionsError ? null : transactions.length === 0 ? (
                <div className="empty-state">
                  <h2>Esta cuenta aún no tiene movimientos</h2>
                  <p>Puedes añadir un movimiento o importar un extracto.</p>
                </div>
              ) : (
                <div className="transaction-list">
                  {sortedTransactions.map((transaction) => (
                    <TransactionCard
                      account={selectedAccount}
                      categories={categories}
                      categoriesById={categoriesById}
                      categoryEditingId={categoryEditingId}
                      categoryEditId={categoryEditId}
                      editingId={editingId}
                      editForm={editingId === transaction.id ? editForm : null}
                      isImporting={isImporting}
                      isBusy={busyTransactionId === transaction.id}
                      key={transaction.id}
                      onCancelEdit={cancelTransactionEdit}
                      onCancelCategoryEdit={cancelCategoryEditing}
                      onChangeEdit={updateEditForm}
                      onChangeCategory={updateCategoryEdit}
                      onDelete={deleteTransaction}
                      onEdit={startEditing}
                      onEditCategory={startCategoryEditing}
                      onSaveEdit={saveTransaction}
                      onSaveCategory={saveCategory}
                      pendingDeleteId={pendingDeleteId}
                      transaction={transaction}
                    />
                  ))}
                </div>
              )}
            </>
          ) : null}
        </>
      )}
    </section>
  );
}
