const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8010";

/** Call the API. On failure, throws an Error with a clear message and any field errors. */
async function request(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(API_URL + path, {
      method,
      headers: body && { "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new Error(`Cannot reach the server. Check that the backend is running on ${API_URL}.`);
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(data?.detail ?? "Something went wrong on the server. Please try again.");
    error.fields = data?.errors ?? {};
    throw error;
  }
  return data;
}

export function listTickets({ category, priority, needsReview, search }) {
  const params = new URLSearchParams();
  if (category) params.set("category", category);
  if (priority) params.set("priority", priority);
  if (needsReview) params.set("needs_review", "true");
  if (search) params.set("search", search);
  return request(`/tickets?${params}`);
}

export const createTicket = (data) => request("/tickets", "POST", data);
export const updateTicket = (id, changes) => request(`/tickets/${id}`, "PATCH", changes);
export const retryAnalysis = (id) => request(`/tickets/${id}/analyze`, "POST");
