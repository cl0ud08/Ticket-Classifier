# AI Support Ticket Classifier

A web app that helps support teams sort customer messages: it uses AI to classify each ticket and draft a reply, and flags the tickets a person should check.

![Ticket form, ticket list and an open ticket](docs/dashboard.png)

The screenshots use made-up tickets and sample AI answers.

## Features

- Submit a ticket with a name, email, subject and message, with clear errors for invalid input
- AI sets the category, priority, sentiment and department, and writes a summary and a draft reply
- Fixed keyword rules can raise the priority, but never lower it
- Tickets that are critical, sensitive, unclear, matched by a rule or not analyzed are flagged for review, with the reason
- Search tickets, and filter them by category, priority and review flag
- Staff can edit, save and copy the reply, change the status and mark a ticket as reviewed. The app does not send emails
- If the AI fails, the ticket is kept and the analysis can be retried

## Tech stack

| Part | Technology | Why |
|---|---|---|
| Frontend | React, Vite, plain CSS | The app is one page, so it needs no UI library |
| Backend | FastAPI | Checks input using Python types and creates API docs |
| Database | SQLite, SQLModel | No database server to install, and one library for tables and validation |
| AI | Google Gemini (`gemini-3.1-flash-lite`) | Returns JSON in a fixed format, which the app then checks |
| Tests | pytest | Runs the API with a fake AI, so no key or network is needed |

## How it works

![Architecture: browser, FastAPI backend, Gemini and SQLite, with the ticket flow in five steps](docs/architecture.png)

The numbers show the order of the steps for a new ticket. The ticket is saved before the AI call, so an AI failure does not lose it.

Backend files:

- `main.py`: API routes, CORS and error messages
- `models.py`: ticket table, allowed values and validation
- `database.py`: SQLite connection and sessions
- `service.py`: ticket flow, updates, search and filters
- `ai.py`: Gemini prompt, call and one retry
- `safety.py`: keyword rules and review reasons
- `eval.py`: checks real Gemini on 11 sample messages
- `test_tickets.py`: backend tests

![An open ticket with its AI summary, review reasons and reply](docs/ticket-review.png)

## Getting started

You need Python 3.11+, Node.js 20.19+ (20.x) or 22.12+, and a Gemini API key.

1. Clone this repository and open a terminal in its folder.

2. Install the backend:

   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

   On Windows, activate with `.venv\Scripts\activate` instead.

3. Create the `.env` file, then set `AI_API_KEY` in it to your Gemini key:

   ```bash
   cp .env.example .env
   ```

4. Start the backend. The first start creates the database, `backend/tickets.db`.

   ```bash
   uvicorn main:app --port 8010
   ```

5. In a second terminal, from the project folder, start the frontend:

   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

6. Open http://localhost:5173.

Keep both ports as they are: the frontend calls port 8010, and the backend only allows browser requests from port 5173.

## API

The base URL is `http://localhost:8010`. Interactive docs are at http://localhost:8010/docs.

| Method | Path | Purpose |
|---|---|---|
| POST | `/tickets` | Save and analyze a ticket |
| GET | `/tickets` | List tickets, newest first. Filters: `category`, `priority`, `needs_review`, `search` |
| GET | `/tickets/{ticket_id}` | Get one ticket |
| PATCH | `/tickets/{ticket_id}` | Change the status, save a reply or mark as reviewed |
| POST | `/tickets/{ticket_id}/analyze` | Retry a ticket the AI has not analyzed |

[Spec.md](Spec.md) lists the fields, safety rules and error codes.

## Testing

Run these from `backend/` with the virtual environment active:

```bash
python -m pytest
python eval.py
```

- **Backend tests:** all 149 pass. They use a fake AI and temporary databases.
- **`eval.py`:** passed 11 of 11 in one run. This is a small test set, and AI answers can change between runs. It needs the API key, calls real Gemini and saves nothing.

[TESTING.md](TESTING.md) has the manual tests, browser checks, evaluation results and bugs found.

## Key decisions

- **Save before the AI call.** If Gemini fails, the customer's message is already stored and staff can retry. The trade-off is that the form still waits for the AI.
- **Safety rules in code as well as AI.** The AI can fail or miss something, so security and payment words are always checked by code. The trade-off is that some harmless messages are flagged.
- **SQLite for the prototype.** It needs no setup. Only one write can happen at a time, so I would move to PostgreSQL for many users.

## Limits and next steps

- The form waits for the AI, which can take up to 40 seconds.
- Retry tracking assumes one backend process.
- Keyword rules can miss new wording or flag harmless messages.
- There is no login, so anyone who can reach the app can read and change tickets.
- Ticket subjects and messages go to Gemini, so use made-up customer data.

For production, I would:

- Add staff login and access control
- Analyze tickets in the background, so the form does not wait
- Track running analyses in a shared database such as PostgreSQL, so several backend processes can run
- Agree on how customer data is handled, and remove personal details before the AI call
- Test the AI and the keyword rules on a larger set of messages

## AI use

I used Claude, Claude Code and ChatGPT as AI assistants to plan, write and test this project. The checks done by Claude Code are recorded in [TESTING.md](TESTING.md).
