import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../auth";

const DEMOS = [
  { user: "demo", pass: "demo", label: "Demo User" },
  { user: "sales", pass: "sales123", label: "Alex Sales" },
  { user: "manager", pass: "manager123", label: "Morgan Manager" },
];

export default function Login() {
  const { user, login } = useAuth();
  const [username, setUsername] = useState("demo");
  const [password, setPassword] = useState("demo");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(username, password);
    } catch (err) {
      setError(err.message || "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-atmosphere" aria-hidden />
      <section className="login-panel">
        <p className="login-brand">PulseCRM</p>
        <h1>Close deals with an AI copilot at your side.</h1>
        <p className="lede">
          Dummy auth for sales executives — pick a demo account or sign in below.
        </p>

        <form onSubmit={handleSubmit} className="login-form">
          <label>
            Username
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit" className="primary" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>

        <div className="demo-accounts">
          {DEMOS.map((d) => (
            <button
              key={d.user}
              type="button"
              className="demo-pill"
              onClick={() => {
                setUsername(d.user);
                setPassword(d.pass);
              }}
            >
              {d.label}
              <span>
                {d.user} / {d.pass}
              </span>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
