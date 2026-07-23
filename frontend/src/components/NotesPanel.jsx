import { useState } from "react";
import { notesApi } from "../api";

const TYPES = ["general", "meeting", "call", "email"];

export default function NotesPanel({ customerId, notes, onChanged }) {
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [noteType, setNoteType] = useState("general");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleAdd(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await notesApi.create({
        customer_id: customerId,
        title,
        content,
        note_type: noteType,
      });
      setTitle("");
      setContent("");
      setNoteType("general");
      await onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(noteId) {
    if (!window.confirm("Delete this note?")) return;
    try {
      await notesApi.remove(noteId);
      await onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="split">
      <form className="note-form" onSubmit={handleAdd}>
        <h2>Add note</h2>
        <label>
          Title
          <input value={title} onChange={(e) => setTitle(e.target.value)} />
        </label>
        <label>
          Type
          <select value={noteType} onChange={(e) => setNoteType(e.target.value)}>
            {TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>
        <label>
          Content *
          <textarea
            required
            rows={5}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Call outcome, meeting notes, objections…"
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit" className="primary" disabled={busy}>
          {busy ? "Saving…" : "Save note"}
        </button>
      </form>

      <div className="note-list">
        <h2>Customer notes</h2>
        {notes.length === 0 ? (
          <p className="muted">No notes yet.</p>
        ) : (
          notes.map((n) => (
            <article key={n.id} className="note-item">
              <header>
                <strong>{n.title || n.note_type}</strong>
                <span className="status">{n.note_type}</span>
              </header>
              <p>{n.content}</p>
              <footer>
                <small>
                  {n.author} · {new Date(n.created_at).toLocaleString()}
                </small>
                <button type="button" className="ghost" onClick={() => handleDelete(n.id)}>
                  Delete
                </button>
              </footer>
            </article>
          ))
        )}
      </div>
    </div>
  );
}
