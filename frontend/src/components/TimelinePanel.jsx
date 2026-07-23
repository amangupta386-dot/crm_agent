const ICONS = {
  created: "●",
  updated: "◆",
  note_added: "✎",
  status_changed: "⇄",
  ai_action: "✦",
};

export default function TimelinePanel({ events }) {
  if (!events.length) {
    return <p className="muted">No timeline events yet.</p>;
  }

  return (
    <ol className="timeline">
      {events.map((e) => (
        <li key={e.id}>
          <span className={`tl-dot tl-${e.event_type}`} aria-hidden>
            {ICONS[e.event_type] || "•"}
          </span>
          <div className="tl-body">
            <div className="tl-head">
              <strong>{e.title}</strong>
              <time>{new Date(e.created_at).toLocaleString()}</time>
            </div>
            {e.detail && <p>{e.detail}</p>}
            <small>
              {e.event_type} · {e.actor}
            </small>
          </div>
        </li>
      ))}
    </ol>
  );
}
