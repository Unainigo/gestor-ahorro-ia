import { useNavigate } from "react-router-dom";

import { useAuth } from "../hooks/useAuth.js";
import { getInitials } from "../utils/finance.js";

export default function Profile() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  if (!user) {
    return (
      <section className="feature-page" aria-labelledby="profile-title">
        <h1 id="profile-title">Perfil</h1>
        <p className="notice notice--error" role="alert">
          No se pudo cargar la información del perfil.
        </p>
      </section>
    );
  }

  return (
    <section className="feature-page" aria-labelledby="profile-title">
      <header className="page-heading">
        <div>
          <p className="eyebrow">Tu cuenta</p>
          <h1 id="profile-title">Perfil</h1>
          <p>Consulta la información asociada a tu sesión.</p>
        </div>
      </header>

      <section className="surface-card profile-card" aria-label="Datos del perfil">
        <div className="profile-identity">
          <div className="profile-avatar" aria-hidden="true">
            {getInitials(user) || "·"}
          </div>
          <div>
            <h2>{`${user.first_name || ""} ${user.last_name || ""}`.trim()}</h2>
          </div>
        </div>
        <dl className="profile-details">
          <div>
            <dt>Nombre</dt>
            <dd>{user.first_name || "—"}</dd>
          </div>
          <div>
            <dt>Apellidos</dt>
            <dd>{user.last_name || "—"}</dd>
          </div>
          <div>
            <dt>Correo electrónico</dt>
            <dd>{user.email || "—"}</dd>
          </div>
          <div>
            <dt>Estado</dt>
            <dd>
              <span
                className={`status-pill ${
                  user.is_active
                    ? "status-pill--active"
                    : "status-pill--inactive"
                }`}
              >
                {user.is_active ? "Activo" : "Inactivo"}
              </span>
            </dd>
          </div>
        </dl>
        <button
          className="button button--primary profile-logout"
          onClick={handleLogout}
          type="button"
        >
          Cerrar sesión
        </button>
      </section>
    </section>
  );
}