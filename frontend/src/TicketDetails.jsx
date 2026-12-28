import { useState } from "react";
import PriorityBadge from "./PriorityBadge.jsx";

const STATUSES = ["Open", "In Progress", "Resolved"];
const REASONS = {
  rule_matched: "Safety rule matched",
  urgent: "Critical priority",
  sensitive: "Sensitive request",
  unclear: "Unclear message",
  ai_failed: "AI analysis failed",
};

export default function TicketDetails({
  ticket,
  draft,
  activity,
  onBack,
  onDraft,
  onUpdate,
  onSaveReply,
  onRetry,
}) {
  const [copyResult, setCopyResult] = useState("");

  if (!ticket) {
    return (
      <section className="panel details empty">
        <p className="hint">Select a ticket to see its details.</p>
      </section>
    );
  }

  const isBusy = Boolean(activity.busy);
  const isAnalyzed = ticket.category !== null;
  const savedText = ticket.final_response ?? ticket.suggested_response ?? "";
  const reply = draft ?? savedText;
  const isUnsaved = reply !== savedText;

  let replyLabel = "Reply";
  if (ticket.final_response) replyLabel = "Saved reply";
  else if (ticket.suggested_response) replyLabel = "AI draft - review before using";

  async function copyReply() {
    try {
      await navigator.clipboard.writeText(reply);
      setCopyResult("Copied.");
    } catch {
      setCopyResult("Could not copy. Select the text and copy it yourself.");
    }
  }

  return (
    <section className="panel details">
      <button className="back" onClick={onBack}>
        Back to tickets
      </button>
      <div className="ticket-title">
        <h2>
          #{ticket.id} {ticket.subject}
        </h2>
        <PriorityBadge priority={ticket.priority} />
      </div>
      <p className="hint">
        {ticket.customer_name} · {ticket.customer_email} ·{" "}
        {new Date(ticket.created_at).toLocaleString()}
      </p>

      {!isAnalyzed && (
        <div className="notice warning">
          {ticket.review_reasons.includes("ai_failed")
            ? "AI analysis failed. You can retry."
            : "This ticket has no AI analysis yet."}{" "}
          <button onClick={onRetry} disabled={isBusy}>
            {activity.busy === "Analyzing..." ? "Analyzing..." : "Retry analysis"}
          </button>
        </div>
      )}

      <label className="status">
        Status
        <select
          value={ticket.status}
          disabled={isBusy}
          onChange={(event) => onUpdate({ status: event.target.value }, "Status updated.")}
        >
          {STATUSES.map((status) => (
            <option key={status}>{status}</option>
          ))}
        </select>
      </label>

      <h3>Customer message</h3>
      <p className="message">{ticket.message}</p>

      <div className="box">
        <h3>AI analysis</h3>
        <p>{ticket.summary ?? "Not available"}</p>
        <dl>
          <div>
            <dt>Category</dt>
            <dd>{ticket.category ?? "Not available"}</dd>
          </div>
          <div>
            <dt>Department</dt>
            <dd>{ticket.department ?? "Not available"}</dd>
          </div>
          <div>
            <dt>Sentiment</dt>
            <dd>{ticket.sentiment ?? "Not available"}</dd>
          </div>
        </dl>
      </div>

      <div className={ticket.needs_review ? "box needs-review" : "box"}>
        <h3>Human review</h3>
        {ticket.review_reasons.length === 0 && (
          <p>{ticket.needs_review ? "Needed until the ticket is analyzed" : "Not needed"}</p>
        )}
        {ticket.review_reasons.length > 0 && (
          <>
            <p>{ticket.needs_review ? "Needed because:" : "Reviewed. It was needed because:"}</p>
            <ul>
              {ticket.review_reasons.map((reason) => (
                <li key={reason}>{REASONS[reason] ?? reason}</li>
              ))}
            </ul>
          </>
        )}
        {ticket.needs_review && (
          <button
            disabled={isBusy}
            onClick={() => onUpdate({ needs_review: false }, "Marked as reviewed.")}
          >
            Mark as reviewed
          </button>
        )}
      </div>

      <label className="reply">
        {replyLabel}
        <textarea
          rows={8}
          value={reply}
          disabled={activity.busy === "Saving..."}
          onChange={(event) => {
            onDraft(event.target.value);
            setCopyResult("");
          }}
        />
      </label>
      <div className="actions">
        <button
          className="primary"
          disabled={isBusy || !reply.trim()}
          onClick={() => onSaveReply(reply)}
        >
          Save reply
        </button>
        <button disabled={!reply.trim()} onClick={copyReply}>
          Copy
        </button>
        {isUnsaved && <span className="hint">Unsaved changes</span>}
        <span className="hint" role="status">
          {copyResult}
        </span>
      </div>

      <div role="status">
        {activity.busy && <p className="hint">{activity.busy}</p>}
        {activity.message && <p className="notice success">{activity.message}</p>}
        {activity.error && <p className="notice error">{activity.error}</p>}
      </div>
    </section>
  );
}
