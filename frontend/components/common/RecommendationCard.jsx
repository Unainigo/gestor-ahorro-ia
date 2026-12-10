import {
  getCategoryLabel,
  getPriorityLabel,
} from "../../utils/finance.js";

export default function RecommendationCard({
  recommendation,
  showIne = false,
}) {
  const category =
    recommendation.category_name ||
    recommendation.category_training_label ||
    recommendation.training_label;

  return (
    <article
      className={`recommendation-card recommendation-card--${String(
        recommendation.priority || "low",
      ).toLowerCase()}`}
    >
      <span className="status-pill status-pill--neutral">
        Prioridad {getPriorityLabel(recommendation.priority)}
      </span>
      <h3>{recommendation.title}</h3>
      <p>{recommendation.message}</p>
      {category && (
        <p className="recommendation-card__category">
          Categoría: {getCategoryLabel({ name: recommendation.category_name, category_training_label: category })}
        </p>
      )}
      {showIne && recommendation.ine_name && (
        <p className="recommendation-card__context">
          Clasificación INE: {recommendation.ine_name}
          {recommendation.ine_code ? ` (${recommendation.ine_code})` : ""}
        </p>
      )}
    </article>
  );
}
