# Spec: Support Ticket Classifier

Based on `assignment.pdf`. Points the PDF leaves open are listed in section 7.

## 1. Ticket fields

| Field | Set by | Allowed values |
|---|---|---|
| `id` | App | Number, automatic |
| `customer_name` | Customer | Required, 1-100 characters |
| `customer_email` | Customer | Required, valid email address |
| `subject` | Customer | Required, 1-200 characters |
| `message` | Customer | Required, 1-5000 characters, at least one letter |
| `category` | AI | `Technical Support`, `Billing and Payments`, `Account and Login`, `Feature Request`, `General Inquiry`, `Complaint` |
| `priority` | AI and rules | `Critical`, `High`, `Medium`, `Low` |
| `sentiment` | AI | `Positive`, `Negative`, `Neutral` |
| `department` | AI | `Technical Team`, `Billing Team`, `Account Security Team`, `Product Team`, `Customer Care Team` |
| `summary` | AI | Text, 1-2 sentences |
| `suggested_response` | AI | Text, draft reply |
| `final_response` | Support team | Approved reply, `null` until approved |
| `status` | Support team | `Open` (default), `In Progress`, `Resolved` |
| `needs_review` | Rules | `true`, `false` |
| `review_reasons` | Rules | List of `rule_matched`, `urgent`, `sensitive`, `unclear`, `ai_failed` |
| `created_at` | App | UTC date and time, automatic |

- Spaces are trimmed before validation, so a message of only spaces is empty.
- AI fields are `null` until the AI succeeds. Safety rules can still set `priority`.
- All columns are created in section 1, because SQLite tables do not update themselves.

Priority guide for the AI:

- **Critical:** security risk, or a full outage affecting a business
- **High:** customer is blocked, or money was charged wrongly
- **Medium:** a problem that does not block the customer, has a workaround, or a service complaint
- **Low:** feature requests, feedback and general questions

## 2. API

Base URL: `http://localhost:8010`. CORS allows `http://localhost:5173` only.

| Method and path | Purpose | Success | Errors |
|---|---|---|---|
| `POST /tickets` | Save and analyze a ticket | 201 | 422 |
| `GET /tickets` | List tickets, newest first | 200 | 422 |
| `GET /tickets/{id}` | Get one ticket | 200 | 404 |
| `PATCH /tickets/{id}` | Update a ticket | 200 | 404, 422 |
| `POST /tickets/{id}/analyze` | Retry a ticket the AI has not analyzed | 200 | 404, 409 if already analyzed |

- `GET /tickets` filters, combined with AND: `category`, `priority`, `search`.
- `search` ignores case and checks name, email, subject, message and summary.
- `PATCH` accepts `status`, `final_response` (not empty) and `needs_review` (only `false`).
- An AI failure still returns 201, because the ticket was saved.

## 3. Ticket flow

1. The customer submits the form.
2. The API validates it. Invalid input returns 422 and nothing is saved.
3. **The ticket is saved and committed before the AI is called.** It starts as `Open`,
   with `needs_review` true and reason `ai_failed`. The safety rules run before this
   save, so their priority and reasons are stored too. Even a crash during the AI call
   leaves a saved ticket that is flagged and can be retried.
4. `ai.py` makes one Gemini call that returns all AI fields plus `is_unclear` and
   `is_sensitive` as JSON. If it fails, it is tried once more.
5. The result is checked against the allowed values.
6. `safety.py` applies the rules below again and works out the review reasons again.
7. The ticket is updated and returned.
8. The support team edits and approves the draft reply. The app does not send emails.

The prompt treats the message as data, ignores instructions inside it, and does not
promise refunds or invent facts.

### Safety rules

Rules can raise the priority but never lower it. They run even if the AI fails. They check
the subject and the message for whole words in any case, so "hackathon" does not match "hack".

| Priority | Words and phrases |
|---|---|
| `Critical` | hack, hacked, hacker, hacking, unauthorized, unauthorised, suspicious, unfamiliar, phishing, accessed my account, 500 error, error 500, site is down, website is down |
| At least `High` | refund, refunds, refunded, charged twice, double charged, double-charged, deducted twice |

### Human review

| Reason | When |
|---|---|
| `rule_matched` | A safety rule matches |
| `urgent` | The final priority is `Critical` |
| `sensitive` | The AI sets `is_sensitive`: security, fraud, legal threats, leaked data or safety. Ordinary login and billing problems are not sensitive |
| `unclear` | The AI sets `is_unclear`. The draft asks for details |
| `ai_failed` | Error, 20-second timeout or invalid result, twice in a row |

`needs_review` is `true` when there is at least one reason. Each reason is saved once.
Marking a ticket as reviewed sets `needs_review` to `false` and keeps the reasons.

## 4. Screens

One React page with two views and plain CSS.

**Submit Ticket**
- Name, email, subject and message, with error text beside invalid fields
- Button shows "Analyzing..." and is disabled while waiting
- Success shows the ticket number. An error keeps the form contents.

**Dashboard**
- Search box, category filter and priority filter
- List: number, customer, subject, category, priority, sentiment, status, review badge
- Loading, error and "No tickets found" states
- Details: customer, message, summary, department, review reasons, status dropdown
- Editable reply with **Approve response**, plus **Mark as reviewed** and **Retry analysis**

## 5. Tests

Pytest uses an in-memory database and a fake AI. It never touches the running app.

- **Submission:** valid ticket returns 201. Each kind of invalid input returns 422 and saves nothing.
- **Save first:** the fake AI checks that the ticket is already in the database when called.
- **AI failure:** error, timeout and invalid values are tried once more, then keep the ticket, flagged `ai_failed`.
- **Retry:** works after a failure, returns 409 if already analyzed.
- **Safety:** every rule, and priority is never lowered.
- **Dashboard:** category, priority and search, alone and combined.
- **Updates:** status, approval and review changes. Invalid status is 422, missing ticket is 404.

Manual checks with real Gemini, on a separate database and port:

| Message | Category | Priority | Sentiment | Review |
|---|---|---|---|---|
| 1. Unable to log in | Account and Login | High | Negative or Neutral | No |
| 2. Charged twice | Billing and Payments | High | Negative or Neutral | `rule_matched` |
| 3. 500 error | Technical Support | Critical | Negative | `rule_matched`, `urgent` |
| 4. Export to Excel | Feature Request | Low | Neutral or Positive | No |
| 5. Great support | General Inquiry | Low | Positive | No |
| 6. Suspicious login | Account and Login | Critical | Negative | `rule_matched`, `urgent`, `sensitive` |
| 7. "help" (extra) | General Inquiry | Any | Any | `unclear` |

## 6. Build order

1. Submission  2. AI classification  3. AI response  4. Dashboard  5. Validation and errors

Each section includes its tests. The approve button arrives with the dashboard in step 4.

## 7. Unclear in the PDF

| Question | Our choice |
|---|---|
| Which departments exist? | The five teams in section 1 |
| What separates the priority levels? | The priority guide in section 1 |
| Where does positive feedback go? | `General Inquiry` |
| Complaint about billing: which category? | The specific problem. `Complaint` is for general dissatisfaction |
| What counts as urgent, sensitive or unclear? | The safety rules in section 3 |
| What is an invalid message? | Empty, no letters, or over 5000 characters |
| Does "using" a response mean emailing it? | No, approving only saves it |
| Do customers and support staff need separate access? | No, both views are open with no login |
| Can staff correct the AI's category or priority? | Not requested, so not included |
