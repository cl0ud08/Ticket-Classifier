import { useState } from "react";
import { createTicket } from "./api.js";

const EMPTY_FORM = { customer_name: "", customer_email: "", subject: "", message: "" };

export default function TicketForm({ onCreated }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState(null);
  const [created, setCreated] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault();
    setAnalyzing(true);
    setError(null);
    setCreated(null);
    try {
      const ticket = await createTicket(form);
      setForm(EMPTY_FORM);
      setCreated(ticket);
      onCreated(ticket);
    } catch (error) {
      setError(error);
    } finally {
      setAnalyzing(false);
    }
  }

  function renderField(name, label, Input = "input", props = {}) {
    const fieldError = error?.fields?.[name];
    return (
      <label>
        {label}
        <Input
          {...props}
          name={name}
          value={form[name]}
          onChange={(event) => setForm({ ...form, [name]: event.target.value })}
          aria-invalid={Boolean(fieldError)}
          aria-describedby={fieldError && `${name}-error`}
        />
        {fieldError && (
          <span className="field-error" id={`${name}-error`}>
            {fieldError}
          </span>
        )}
      </label>
    );
  }

  const hasFieldErrors = Object.keys(error?.fields ?? {}).length > 0;

  return (
    <section className="panel">
      <h2>New ticket</h2>
      {/* The API checks the fields, so all error messages come from one place. */}
      <form onSubmit={handleSubmit} noValidate>
        <fieldset disabled={analyzing}>
          <div className="row">
            {renderField("customer_name", "Customer name")}
            {renderField("customer_email", "Customer email", "input", { type: "email" })}
          </div>
          {renderField("subject", "Subject")}
          {renderField("message", "Message", "textarea", { rows: 2 })}
          <button className="primary">{analyzing ? "Analyzing..." : "Submit ticket"}</button>
        </fieldset>
      </form>
      <div role="status">
        {analyzing && <p className="hint">This can take up to 40 seconds.</p>}
        {error && (
          <p className="notice error">
            {hasFieldErrors ? "Please correct the fields above." : error.message}
          </p>
        )}
        {created?.category && (
          <p className="notice success">Ticket #{created.id} was submitted and analyzed.</p>
        )}
        {created && !created.category && (
          <p className="notice warning">
            Ticket #{created.id} was saved, but the AI analysis failed. Open it to retry.
          </p>
        )}
      </div>
    </section>
  );
}
