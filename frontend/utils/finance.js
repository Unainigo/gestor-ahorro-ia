export const ACCOUNT_TYPE_LABELS = {
  checking: "Cuenta corriente",
  savings: "Cuenta de ahorro",
  credit: "Crédito",
  investment: "Inversión",
};

export const ACCOUNT_TYPES = Object.keys(ACCOUNT_TYPE_LABELS);
export const CURRENCIES = ["EUR", "USD", "GBP", "CHF"];

export const COVERAGE_LABELS = {
  HIGH: "Cobertura alta",
  MEDIUM: "Cobertura media",
  LOW: "Cobertura limitada",
};

export const COVERAGE_MESSAGES = {
  HIGH: "La mayor parte de tus movimientos está categorizada.",
  MEDIUM:
    "Una parte de tus movimientos todavía no está categorizada. El análisis puede mejorar a medida que aumente la cobertura.",
  LOW:
    "Este análisis se basa solo en una parte de tus movimientos. Interpreta las recomendaciones como orientativas.",
};

export const PRIORITY_LABELS = {
  CRITICAL: "Crítica",
  HIGH: "Alta",
  MEDIUM: "Media",
  LOW: "Baja",
};

const PRIORITY_ORDER = {
  CRITICAL: 0,
  HIGH: 1,
  MEDIUM: 2,
  LOW: 3,
};

const CATEGORY_LABELS = {
  leisure: "Ocio",
  other: "Otros",
  restaurant: "Restaurantes",
  streaming: "Streaming",
  subscriptions: "Suscripciones",
  supermarket: "Supermercado",
  transfer: "Transferencias",
};

export function formatMoney(value, currency) {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return "—";

  try {
    return new Intl.NumberFormat("es-ES", {
      style: "currency",
      currency,
    }).format(amount);
  } catch {
    return `${amount.toLocaleString("es-ES")} ${currency}`;
  }
}

export function formatPercent(value) {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return "—";
  return new Intl.NumberFormat("es-ES", {
    maximumFractionDigits: 1,
  }).format(amount);
}

export function formatDate(value) {
  if (!value) return "—";
  const date = /^\d{4}-\d{2}-\d{2}$/.test(value)
    ? new Date(`${value}T00:00:00`)
    : new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("es-ES", { dateStyle: "medium" }).format(date);
}

export function formatMonth(value, options = { month: "long", year: "numeric" }) {
  const match = /^(\d{4})-(\d{2})$/.exec(value || "");
  if (!match) return value || "—";
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, 1));
  return new Intl.DateTimeFormat("es-ES", {
    ...options,
    timeZone: "UTC",
  }).format(date);
}

export function formatAnalysisPeriod(window) {
  if (!window) return "";
  const from = window.from || window.from_month;
  const to = window.to || window.through_month;
  if (from && to) {
    const formatBoundary = (value) =>
      /^\d{4}-\d{2}$/.test(value) ? formatMonth(value) : formatDate(value);
    return `Del ${formatBoundary(from)} al ${formatBoundary(to)}`;
  }
  if (Number.isFinite(Number(window.months)) && Number(window.months) > 0) {
    return `Últimos ${window.months} meses completos`;
  }
  return "";
}

export function getCoverageLabel(level) {
  return COVERAGE_LABELS[String(level || "").toUpperCase()] || "Cobertura no disponible";
}

export function getCoverageMessage(level) {
  return COVERAGE_MESSAGES[String(level || "").toUpperCase()] || "";
}

export function getInitials(user) {
  return [user?.first_name, user?.last_name]
    .map((value) => String(value || "").trim())
    .filter(Boolean)
    .map((value) => value[0].toLocaleUpperCase("es-ES"))
    .join("")
    .slice(0, 2);
}

export function getPriorityLabel(priority) {
  return PRIORITY_LABELS[String(priority || "").toUpperCase()] || "Prioridad";
}

export function sortRecommendations(recommendations = []) {
  return [...recommendations].sort((left, right) => {
    const leftOrder =
      PRIORITY_ORDER[String(left.priority || "").toUpperCase()] ?? 4;
    const rightOrder =
      PRIORITY_ORDER[String(right.priority || "").toUpperCase()] ?? 4;
    return leftOrder - rightOrder;
  });
}

export function getCategoryLabel(category) {
  const name = category?.name || category?.ine_name;
  if (name) return name;
  const label = String(
    category?.category_training_label || category?.training_label || "",
  ).toLowerCase();
  if (CATEGORY_LABELS[label]) return CATEGORY_LABELS[label];
  if (!label) return "Categoría";
  return label
    .replace(/[_-]+/g, " ")
    .replace(/\b\p{L}/gu, (letter) => letter.toLocaleUpperCase("es-ES"));
}

export function isImportedTransaction(transaction) {
  return transaction.external_transaction_id != null;
}

export function getLatestClassification(classifications = []) {
  return [...classifications].sort((left, right) =>
    String(left.created_at || "").localeCompare(
      String(right.created_at || ""),
    ),
  ).at(-1);
}

export function isNotFoundError(error) {
  return error?.response?.status === 404;
}

export function getSafeFileName(fileName) {
  return (fileName || "")
    .replace(/[\\/]/g, "/")
    .split("/")
    .at(-1)
    .replace(/[\u0000-\u001f\u007f]/g, "")
    .slice(0, 255);
}
