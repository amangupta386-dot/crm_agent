import { useState } from "react";
import { aiApi } from "../api";

const ACTIONS = [
  {
    key: "follow",
    title: "Follow-up email",
    desc: "Draft a concise email from CRM context.",
    run: (id, extra) => aiApi.followUpEmail(id, extra),
  },
  {
    key: "summarize",
    title: "Summarize notes",
    desc: "Briefing for a busy sales exec.",
    run: (id) => aiApi.summarizeNotes(id),
  },
  {
    key: "nba",
    title: "Next best action",
    desc: "One concrete recommended move.",
    run: (id, extra) => aiApi.nextBestAction(id, extra),
  },
];

export default function AIPanel({ customerId, onGenerated }) {
  const [extra, setExtra] = useState("");
  const [meetingTitle, setMeetingTitle] = useState("Sales Meeting");
  const [meetingNotes, setMeetingNotes] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState("");

  async function runAction(action) {
    setBusy(action.key);
    setError("");
    try {
      const data = await action.run(customerId, extra);
      setResult(data);
      await onGenerated?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(null);
    }
  }

  async function runMeeting(e) {
    e.preventDefault();
    setBusy("meeting");
    setError("");
    try {
      const data = await aiApi.meetingSummary(customerId, meetingNotes, meetingTitle);
      setResult(data);
      setMeetingNotes("");
      await onGenerated?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(null);
    }
  }

  async function copyResult() {
    if (!result?.result) return;
    await navigator.clipboard.writeText(result.result);
  }

  return (
    <div className="ai-layout">
      <div className="ai-actions">
        <label>
          Extra context (optional)
          <textarea
            rows={3}
            value={extra}
            onChange={(e) => setExtra(e.target.value)}
            placeholder="e.g. Mention Q3 budget freeze, ask for intro to CFO"
          />
        </label>

        <div className="ai-grid">
          {ACTIONS.map((a) => (
            <button
              key={a.key}
              type="button"
              className="ai-card"
              disabled={!!busy}
              onClick={() => runAction(a)}
            >
              <strong>{a.title}</strong>
              <span>{a.desc}</span>
              <em>{busy === a.key ? "Generating…" : "Run"}</em>
            </button>
          ))}
        </div>

        <form className="meeting-form" onSubmit={runMeeting}>
          <h2>Meeting summary</h2>
          <label>
            Title
            <input
              value={meetingTitle}
              onChange={(e) => setMeetingTitle(e.target.value)}
            />
          </label>
          <label>
            Raw meeting notes *
            <textarea
              required
              rows={5}
              value={meetingNotes}
              onChange={(e) => setMeetingNotes(e.target.value)}
              placeholder="Paste rough notes from the call…"
            />
          </label>
          <button type="submit" className="primary" disabled={!!busy}>
            {busy === "meeting" ? "Generating…" : "Generate meeting summary"}
          </button>
        </form>
      </div>

      <div className="ai-output">
        <div className="ai-output-head">
          <h2>Output</h2>
          {result && (
            <button type="button" className="ghost" onClick={copyResult}>
              Copy
            </button>
          )}
        </div>
        {error && <p className="error">{error}</p>}
        {!result && !error && (
          <p className="muted">
            Run an AI action to see results. Without an API key, smart offline
            fallbacks are used.
          </p>
        )}
        {result && (
          <>
            <p className="ai-meta">
              Action: {result.action} · Model: {result.model}
              {result.used_fallback ? " · fallback" : ""}
            </p>
            <pre className="ai-result">{result.result}</pre>
          </>
        )}
      </div>
    </div>
  );
}
