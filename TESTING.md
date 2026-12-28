# Manual Testing

I ran these steps by hand in the running app.

| Step | Test | Expected | Result | Status |
|---|---|---|---|---|
| Step 7 | Missing name and email | 422 with clear errors | Got 422 with both errors | Pass |
| Retry | Retry ticket 2 with the correct API key | Ticket is classified, stays Critical and `ai_failed` is removed | Classified as Account and Login, stayed Critical, `ai_failed` was removed | Pass |
| Dashboard | Submit the empty form | Clear errors | Errors were shown | Pass |
| Dashboard | Submit PDF message 2 with real Gemini | Billing and Payments, High, needs review | Got Billing and Payments, High, needs review | Pass |
| Dashboard | Mark a ticket as reviewed | The review reason is kept | The reason was kept | Pass |
| Dashboard | Change the status, save a reply and refresh | Both are still saved | Both were still saved | Pass |
| Dashboard | Leave unsaved reply text | The text is kept | The text was kept | Pass |
| Dashboard | Use the page with the backend down | A clear message | A clear message was shown | Pass |

# Browser Checks by Claude Code

Claude Code ran these with a script in Chrome, on a separate copy and database, with a fake AI
that could be fast, slow or fail. "First run" is before any fixes.

| Check | First run | Final run | Fix |
|---|---|---|---|
| Empty form, bad email, only spaces, no letters: clear errors, nothing saved. Text is kept after a bad email | Pass | Pass | - |
| Submit shows "Analyzing...", double click or double Enter creates one ticket | Pass | Pass | - |
| Category, priority, search and Needs review only, alone and together (32 combinations) | Not run, the test server did not start | Pass | - |
| Status, reply and reviewed are still saved after a refresh | Pass | Pass | - |
| Unsaved reply text is kept when another ticket is opened | Pass | Pass | - |
| A slow Retry does not switch to a different ticket | Pass | Pass | - |
| AI failed: clear message, also when Retry fails | Fail: the Retry error was off screen | Pass | Messages stay at the bottom of the ticket panel |
| Empty list, no results and backend down: clear messages | Pass | Pass | - |
| Long names, subjects and messages at 1200px and 400px | Fail: a long word in the AI summary ran out of the panel | Pass | Long words now wrap |
| Every field has a label, the page works with the keyboard | Pass | Pass | - |
| Ticket list is visible at 1200 by 680 without scrolling | Fail: no tickets visible | Pass, 2 tickets visible | More compact form and filters |
| Selected ticket is highlighted | Pass | Pass | Added a blue bar to make it clearer |
| Success message is visible after saving, at 1200px and 400px | Fail: it could be off screen | Pass | Messages stay at the bottom of the ticket panel |
| At 400px, opening a ticket shows its details | Fail: they open below the list | Fail | Not fixed: scroll down to see them |

Some other checks failed at first because of mistakes in the test script. The script was corrected, not the app.
The 138 backend tests and the frontend build also passed.
