import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { customersApi } from "../api";

const EMPTY = {
  name: "",
  email: "",
  phone: "",
  company: "",
  status: "lead",
  deal_value: 0,
  owner: "sales",
  tags: "",
};

export default function CustomerForm({ mode }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(mode === "edit");

  useEffect(() => {
    if (mode !== "edit") return;
    customersApi
      .get(id)
      .then((c) =>
        setForm({
          name: c.name,
          email: c.email,
          phone: c.phone || "",
          company: c.company || "",
          status: c.status,
          deal_value: c.deal_value || 0,
          owner: c.owner || "sales",
          tags: c.tags || "",
        })
      )
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id, mode]);

  function setField(key, value) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = {
        ...form,
        deal_value: Number(form.deal_value) || 0,
      };
      if (mode === "create") {
        const created = await customersApi.create(body);
        navigate(`/customers/${created.id}`);
      } else {
        await customersApi.update(id, body);
        navigate(`/customers/${id}`);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="muted page">Loading…</p>;

  return (
    <div className="page narrow">
      <header className="page-header">
        <div>
          <p className="crumb">
            <Link to="/">Customers</Link> / {mode === "create" ? "New" : "Edit"}
          </p>
          <h1>{mode === "create" ? "Add customer" : "Edit customer"}</h1>
        </div>
      </header>

      <form className="form-grid" onSubmit={handleSubmit}>
        <label>
          Name *
          <input
            required
            value={form.name}
            onChange={(e) => setField("name", e.target.value)}
          />
        </label>
        <label>
          Email *
          <input
            type="email"
            required
            value={form.email}
            onChange={(e) => setField("email", e.target.value)}
          />
        </label>
        <label>
          Phone
          <input value={form.phone} onChange={(e) => setField("phone", e.target.value)} />
        </label>
        <label>
          Company
          <input
            value={form.company}
            onChange={(e) => setField("company", e.target.value)}
          />
        </label>
        <label>
          Status
          <select value={form.status} onChange={(e) => setField("status", e.target.value)}>
            <option value="lead">lead</option>
            <option value="prospect">prospect</option>
            <option value="customer">customer</option>
            <option value="churned">churned</option>
          </select>
        </label>
        <label>
          Deal value
          <input
            type="number"
            min="0"
            step="100"
            value={form.deal_value}
            onChange={(e) => setField("deal_value", e.target.value)}
          />
        </label>
        <label>
          Owner
          <input value={form.owner} onChange={(e) => setField("owner", e.target.value)} />
        </label>
        <label>
          Tags
          <input
            placeholder="enterprise, saas"
            value={form.tags}
            onChange={(e) => setField("tags", e.target.value)}
          />
        </label>

        {error && <p className="error span-2">{error}</p>}

        <div className="form-actions span-2">
          <button type="submit" className="primary" disabled={busy}>
            {busy ? "Saving…" : mode === "create" ? "Create" : "Save changes"}
          </button>
          <Link className="ghost" to={mode === "edit" ? `/customers/${id}` : "/"}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}
