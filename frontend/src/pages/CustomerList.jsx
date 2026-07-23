import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { customersApi } from "../api";

const STATUSES = ["", "lead", "prospect", "customer", "churned"];

export default function CustomerList() {
  const [customers, setCustomers] = useState([]);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    customersApi
      .list({ q: q || undefined, status: status || undefined })
      .then((data) => {
        if (!cancelled) setCustomers(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [q, status]);

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Customers</h1>
          <p>Pipeline for your book of business.</p>
        </div>
        <Link className="primary" to="/customers/new">
          Add customer
        </Link>
      </header>

      <div className="filters">
        <input
          placeholder="Search name, email, company…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          {STATUSES.map((s) => (
            <option key={s || "all"} value={s}>
              {s ? s : "All statuses"}
            </option>
          ))}
        </select>
      </div>

      {error && <p className="error">{error}</p>}
      {loading ? (
        <p className="muted">Loading…</p>
      ) : customers.length === 0 ? (
        <div className="empty">
          <h2>No customers yet</h2>
          <p>Add your first account to start notes, timeline, and AI assists.</p>
          <Link className="primary" to="/customers/new">
            Create customer
          </Link>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Company</th>
                <th>Status</th>
                <th>Deal</th>
                <th>Owner</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {customers.map((c) => (
                <tr key={c.id}>
                  <td>
                    <Link to={`/customers/${c.id}`} className="row-link">
                      {c.name}
                    </Link>
                    <div className="sub">{c.email}</div>
                  </td>
                  <td>{c.company || "—"}</td>
                  <td>
                    <span className={`status status-${c.status}`}>{c.status}</span>
                  </td>
                  <td>
                    {c.deal_value
                      ? `$${Number(c.deal_value).toLocaleString()}`
                      : "—"}
                  </td>
                  <td>{c.owner}</td>
                  <td className="actions">
                    <Link to={`/customers/${c.id}`}>Open</Link>
                    <Link to={`/customers/${c.id}/edit`}>Edit</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
