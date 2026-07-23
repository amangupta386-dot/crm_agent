import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { customersApi, notesApi, timelineApi } from "../api";
import NotesPanel from "../components/NotesPanel";
import TimelinePanel from "../components/TimelinePanel";
import AIPanel from "../components/AIPanel";

export default function CustomerDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [customer, setCustomer] = useState(null);
  const [notes, setNotes] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [tab, setTab] = useState("notes");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const [c, n, t] = await Promise.all([
      customersApi.get(id),
      notesApi.list(id),
      timelineApi.list(id),
    ]);
    setCustomer(c);
    setNotes(n);
    setTimeline(t);
  }, [id]);

  useEffect(() => {
    setLoading(true);
    refresh()
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [refresh]);

  async function handleDelete() {
    if (!window.confirm("Delete this customer and all notes?")) return;
    try {
      await customersApi.remove(id);
      navigate("/");
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) return <p className="muted page">Loading customer…</p>;
  if (!customer) return <p className="error page">{error || "Customer not found"}</p>;

  return (
    <div className="page">
      <header className="page-header detail-header">
        <div>
          <p className="crumb">
            <Link to="/">Customers</Link> / {customer.name}
          </p>
          <h1>{customer.name}</h1>
          <p className="meta-line">
            <span className={`status status-${customer.status}`}>{customer.status}</span>
            <span>{customer.company || "No company"}</span>
            <span>{customer.email}</span>
            {customer.phone && <span>{customer.phone}</span>}
            <span>
              Deal{" "}
              {customer.deal_value
                ? `$${Number(customer.deal_value).toLocaleString()}`
                : "—"}
            </span>
          </p>
          {customer.tags && (
            <p className="tags">
              {customer.tags.split(",").map((t) => (
                <span key={t.trim()}>{t.trim()}</span>
              ))}
            </p>
          )}
        </div>
        <div className="header-actions">
          <Link className="primary" to={`/customers/${id}/edit`}>
            Edit
          </Link>
          <button type="button" className="danger" onClick={handleDelete}>
            Delete
          </button>
        </div>
      </header>

      {error && <p className="error">{error}</p>}

      <div className="tabs">
        {[
          ["notes", "Notes"],
          ["timeline", "Timeline"],
          ["ai", "AI Assist"],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={tab === key ? "tab active" : "tab"}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "notes" && (
        <NotesPanel
          customerId={Number(id)}
          notes={notes}
          onChanged={refresh}
        />
      )}
      {tab === "timeline" && <TimelinePanel events={timeline} />}
      {tab === "ai" && (
        <AIPanel customerId={Number(id)} onGenerated={refresh} />
      )}
    </div>
  );
}
