import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark" aria-hidden />
          <div>
            <strong>PulseCRM</strong>
            <em>AI sales workspace</em>
          </div>
        </div>
        <nav>
          <NavLink end to="/">
            Customers
          </NavLink>
          <NavLink to="/customers/new">Add customer</NavLink>
        </nav>
        <div className="sidebar-foot">
          <div className="user-chip">
            <span className="avatar">{(user?.full_name || user?.username || "?")[0]}</span>
            <div>
              <strong>{user?.full_name || user?.username}</strong>
              <small>@{user?.username}</small>
            </div>
          </div>
          <button type="button" className="ghost" onClick={handleLogout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
