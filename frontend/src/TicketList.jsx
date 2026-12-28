import PriorityBadge from "./PriorityBadge.jsx";

const CATEGORIES = [
  "Technical Support",
  "Billing and Payments",
  "Account and Login",
  "Feature Request",
  "General Inquiry",
  "Complaint",
];
const PRIORITIES = ["Critical", "High", "Medium", "Low"];

export default function TicketList({
  tickets,
  error,
  filters,
  onFilter,
  onClearFilters,
  onReload,
  openId,
  onOpen,
}) {
  const isFiltered = Object.values(filters).some(Boolean);

  return (
    <section className="panel">
      <h2>Tickets{tickets && !error && ` (${tickets.length})`}</h2>
      <div className="filters">
        <input
          type="search"
          aria-label="Search tickets"
          placeholder="Search tickets"
          value={filters.search}
          onChange={(event) => onFilter({ search: event.target.value })}
        />
        <label className="checkbox">
          <input
            type="checkbox"
            checked={filters.needsReview}
            onChange={(event) => onFilter({ needsReview: event.target.checked })}
          />
          Needs review only
        </label>
        <select
          aria-label="Category"
          value={filters.category}
          onChange={(event) => onFilter({ category: event.target.value })}
        >
          <option value="">All categories</option>
          {CATEGORIES.map((category) => (
            <option key={category}>{category}</option>
          ))}
        </select>
        <select
          aria-label="Priority"
          value={filters.priority}
          onChange={(event) => onFilter({ priority: event.target.value })}
        >
          <option value="">All priorities</option>
          {PRIORITIES.map((priority) => (
            <option key={priority}>{priority}</option>
          ))}
        </select>
      </div>

      {error && (
        <p className="notice error" role="alert">
          {error} <button onClick={onReload}>Try again</button>
        </p>
      )}
      {!error && tickets === null && <p className="hint">Loading tickets...</p>}
      {!error && tickets?.length === 0 && (
        <p className="hint">
          {isFiltered ? "No tickets found. " : "No tickets yet. Submit the first one above."}
          {isFiltered && <button onClick={onClearFilters}>Clear filters</button>}
        </p>
      )}
      {!error && (
        <ul className="tickets">
          {tickets?.map((ticket) => (
            <li key={ticket.id}>
              <button aria-current={ticket.id === openId} onClick={() => onOpen(ticket)}>
                <span className="ticket-title">
                  <strong>
                    #{ticket.id} {ticket.subject}
                  </strong>
                  <PriorityBadge priority={ticket.priority} />
                </span>
                <span className="ticket-meta">
                  <span className="hint">
                    {ticket.customer_name} · {ticket.category ?? "Not analyzed"}
                  </span>
                  <span className="tags">
                    {ticket.needs_review && <span className="tag review">Needs review</span>}
                    <span className="tag">{ticket.status}</span>
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
