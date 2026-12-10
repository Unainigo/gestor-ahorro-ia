export default function SessionLoading() {
  return (
    <main className="session-loading" role="status" aria-live="polite">
      <span className="loading-indicator" aria-hidden="true" />
      <p>Comprobando la sesión...</p>
    </main>
  );
}
