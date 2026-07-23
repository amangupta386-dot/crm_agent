const API_BASE = import.meta.env.VITE_API_URL || "/api";

function getToken() {
  return localStorage.getItem("crm_token");
}

export async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 204) return null;

  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!res.ok) {
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => d.msg).join(", ")
          : `Request failed (${res.status})`;
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const authApi = {
  login: (username, password) =>
    api("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  me: () => api("/auth/me"),
};

export const customersApi = {
  list: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.q) qs.set("q", params.q);
    if (params.status) qs.set("status", params.status);
    const q = qs.toString();
    return api(`/customers${q ? `?${q}` : ""}`);
  },
  get: (id) => api(`/customer/${id}`),
  create: (body) => api("/customers", { method: "POST", body: JSON.stringify(body) }),
  update: (id, body) => api(`/customer/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  remove: (id) => api(`/customer/${id}`, { method: "DELETE" }),
};

export const notesApi = {
  list: (customerId) => api(`/notes/${customerId}`),
  create: (body) => api("/notes", { method: "POST", body: JSON.stringify(body) }),
  remove: (id) => api(`/notes/${id}`, { method: "DELETE" }),
};

export const timelineApi = {
  list: (customerId) => api(`/timeline/${customerId}`),
};

export const aiApi = {
  followUpEmail: (customer_id, extra_context = "") =>
    api("/ai/follow-up-email", {
      method: "POST",
      body: JSON.stringify({ customer_id, extra_context }),
    }),
  summarizeNotes: (customer_id) =>
    api("/ai/summarize-notes", {
      method: "POST",
      body: JSON.stringify({ customer_id }),
    }),
  nextBestAction: (customer_id, extra_context = "") =>
    api("/ai/next-best-action", {
      method: "POST",
      body: JSON.stringify({ customer_id, extra_context }),
    }),
  meetingSummary: (customer_id, meeting_notes, meeting_title = "Sales Meeting") =>
    api("/ai/meeting-summary", {
      method: "POST",
      body: JSON.stringify({ customer_id, meeting_notes, meeting_title }),
    }),
};
