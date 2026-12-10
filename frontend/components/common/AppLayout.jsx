import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth.js";

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const fullName = `${user.first_name} ${user.last_name}`.trim();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" to="/" aria-label="Gestor Ahorro IA, inicio">
          <span className="brand-mark" aria-hidden="true">
            G
          </span>
          <span>Gestor Ahorro IA</span>
        </Link>
        <nav aria-label="Navegación principal">
          <NavLink className="nav-link" end to="/">
            Inicio
          </NavLink>
          <NavLink className="nav-link" to="/accounts">
            Cuentas
          </NavLink>
          <NavLink className="nav-link" to="/transactions">
            Movimientos
          </NavLink>
          <NavLink className="nav-link" to="/forecast">
            Previsiones
          </NavLink>
          <NavLink className="nav-link" to="/recommendations">
            Recomendaciones
          </NavLink>
          <NavLink className="nav-link" to="/profile">
            Perfil
          </NavLink>
        </nav>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <div className="user-summary">
            <span className="user-name">{fullName}</span>
            <span className="user-email">{user.email}</span>
          </div>
          <button
            className="button button--quiet"
            type="button"
            onClick={handleLogout}
          >
            Cerrar sesión
          </button>
        </header>
        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
