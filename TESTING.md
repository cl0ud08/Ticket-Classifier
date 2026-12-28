# Manual Testing

I ran these steps by hand in the running app.

| Step | Test | Expected | Result | Status |
|---|---|---|---|---|
| Step 7 | Missing name and email | 422 with clear errors | Got 422 with both errors | Pass |
| Retry | Retry ticket 2 with the correct API key | Ticket is classified, stays Critical and `ai_failed` is removed | Classified as Account and Login, stayed Critical, `ai_failed` was removed | Pass |
