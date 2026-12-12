# Task 11: Game: Phish or Legit?

**Phase 2. Needs:** task 9.

## Goal
Show ten realistic messages. The player marks each as phishing or legitimate, then sees the clues highlighted. It should teach **checking the sender, the link and the request**, not "look for typos".

## Content
Write 12 items in `backend/phishing_items.json`: 6 phishing and 6 legitimate, mixing email, text messages and login-page links.
```json
{
  "id": "parcel-fee", "kind": "email", "from": "Parcel Service <notice@parcel-service.example.net>",
  "subject": "…", "body": "…", "link": { "text": "…", "url": "https://…" },
  "isPhish": true,
  "clues": [{ "field": "link", "why": "The real domain is the part just before the first single slash." }]
}
```
- Cover lookalike domains, misleading subdomains, link text that differs from the URL, urgency, a changed bank account, and a request for a two-factor code.
- Include legitimate messages that look suspicious, such as a password reset the user asked for.
- **Use invented companies and reserved domains only** (`.example`, `example.com`, `example.net`, `example.org`). No real brands, people or logos.

## Backend (game id `phish`, in `games.py`)
`GET` returns 10 random items in random order, without `isPhish` or `clues`. `check` takes `{ "itemId": "…", "isPhish": true }` in place of `level`, and returns `correct`, `isPhish`, `clues` and `explanation`.

## Page: `frontend/src/games/PhishOrLegit.jsx`
- Show one message at a time in a mock mail window. **Links must not be real `<a href>` elements**: show the URL on hover, focus and tap.
- After answering, highlight each clue with its reason.
- End with a score, the items missed, and separate counts for missed phishing and false alarms.

## Acceptance criteria
- [ ] A test checks that every URL and sender uses a reserved domain, and that every phishing item has at least two clues.
- [ ] `GET` contains neither `isPhish` nor `clues`.
- [ ] Nothing on the page navigates away.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
