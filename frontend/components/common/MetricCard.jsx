export default function MetricCard({ label, value, detail, tone = "neutral" }) {
  return (
    <article className={`metric-card metric-card--${tone}`}>
      <h3>{label}</h3>
      <p className="metric-card__value">{value}</p>
      {detail && <p className="metric-card__detail">{detail}</p>}
    </article>
  );
}
