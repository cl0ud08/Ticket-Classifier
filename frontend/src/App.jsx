import { useEffect, useState } from "react";
import { listTickets, retryAnalysis, updateTicket } from "./api.js";
import TicketDetails from "./TicketDetails.jsx";
import TicketForm from "./TicketForm.jsx";
import TicketList from "./TicketList.jsx";

const NO_FILTERS = { category: "", priority: "", needsReview: false, search: "" };

export default function App() {
  const [filters, setFilters] = useState(NO_FILTERS);
  const [tickets, setTickets] = useState(null); // null until the first load
  const [listError, setListError] = useState("");
  const [reloadCount, setReloadCount] = useState(0);
  const [openTicket, setOpenTicket] = useState(null);
  // Narrow screens show either the list or the open ticket. Wide screens show both.
  const [showDetails, setShowDetails] = useState(false);
  // Both are stored by ticket id, so they survive opening another ticket.
  const [drafts, setDrafts] = useState({}); // unsaved reply text
  const [activity, setActivity] = useState({}); // { busy, message, error }

  useEffect(() => {
    let outdated = false; // true once a newer search replaces this one

    async function load() {
      try {
        const result = await listTickets(filters);
        if (outdated) return;
        setTickets(result);
        // Show the newest version of the open ticket too.
        setOpenTicket((current) => result.find((ticket) => ticket.id === current?.id) ?? current);
        setListError("");
      } catch (error) {
        if (!outdated) setListError(error.message);
      }
    }

    const timer = setTimeout(load, 200); // wait for a pause in typing
    return () => {
      outdated = true;
      clearTimeout(timer);
    };
  }, [filters, reloadCount]);

  // Move the focus when a narrow screen switches view. The back button is hidden on wide screens.
  useEffect(() => {
    const target = showDetails ? ".back" : '.tickets [aria-current="true"]';
    document.querySelector(target)?.focus();
  }, [showDetails]);

  const reload = () => setReloadCount((count) => count + 1);

  function showChanges(ticket) {
    setOpenTicket((current) => (current?.id === ticket.id ? ticket : current));
    reload();
  }

  function handleOpen(ticket) {
    setOpenTicket(ticket);
    setShowDetails(true);
  }

  function setDraft(id, text) {
    setDrafts((current) => ({ ...current, [id]: text }));
  }

  /** Run one action on a ticket and record its progress and result. */
  async function run(id, busy, action, getMessage) {
    const setResult = (result) => setActivity((current) => ({ ...current, [id]: result }));
    setResult({ busy });
    try {
      const ticket = await action();
      showChanges(ticket);
      setResult(getMessage(ticket));
    } catch (error) {
      setResult({ error: error.message });
      reload(); // the ticket may have changed on the server
    }
  }

  function handleCreated(ticket) {
    showChanges(ticket);
    // Do not take staff away from a ticket they are working on.
    setOpenTicket((current) => current ?? ticket);
  }

  const id = openTicket?.id;

  return (
    <>
      <header>
        <h1>Support Tickets</h1>
        <p>AI classifies each ticket and drafts a reply. Your team has the final say.</p>
      </header>
      <main className={showDetails ? "show-details" : undefined}>
        <div className="column">
          <TicketForm onCreated={handleCreated} />
          <TicketList
            tickets={tickets}
            error={listError}
            filters={filters}
            onFilter={(change) => setFilters((current) => ({ ...current, ...change }))}
            onClearFilters={() => setFilters(NO_FILTERS)}
            onReload={reload}
            openId={id}
            onOpen={handleOpen}
          />
        </div>
        <TicketDetails
          key={id}
          ticket={openTicket}
          draft={drafts[id]}
          activity={activity[id] ?? {}}
          onBack={() => setShowDetails(false)}
          onDraft={(text) => {
            setDraft(id, text);
            // Hide an old "Reply saved." once the text changes again.
            if (!activity[id]?.busy) setActivity((current) => ({ ...current, [id]: {} }));
          }}
          onUpdate={(changes, message) =>
            run(id, "Saving...", () => updateTicket(id, changes), () => ({ message }))
          }
          onSaveReply={(text) =>
            run(
              id,
              "Saving...",
              async () => {
                const ticket = await updateTicket(id, { final_response: text });
                setDraft(id, undefined);
                return ticket;
              },
              () => ({ message: "Reply saved." }),
            )
          }
          onRetry={() =>
            run(
              id,
              "Analyzing...",
              () => retryAnalysis(id),
              (ticket) =>
                ticket.category
                  ? { message: "Analysis complete." }
                  : { error: "The AI failed again. Please try again later." },
            )
          }
        />
      </main>
    </>
  );
}
