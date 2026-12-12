# Task 8: Concept: cross-site request forgery (CSRF)

**Phase 1. Needs:** task 5.

## Goal
Show that **browsers attach cookies automatically**, so another site can trigger a request as you, and that SameSite cookies and CSRF tokens stop it. The attack is simulated: nothing is sent to another site.

## Backend: `POST /api/csrf` in `main.py`
Request: `{ "method": "POST", "sameSite": "none", "csrfToken": false }`. `method` is `GET` or `POST`; `sameSite` is `none`, `lax` or `strict`.

The story: a victim logged in to `bank.example` clicks something on `evil.example` that navigates to the bank's transfer URL. The bank checks the login cookie, then the token if it's on.

- The cookie is sent always with `none`, only for `GET` with `lax`, and never with `strict`.
- No cookie: 401, "The bank doesn't know who you are".
- Cookie, token on: 403, "The forged request has no valid token".
- Cookie, token off: 200, money transferred.

Response: `cookieSent`, `status`, `attackWorked`, `request` (raw HTTP text), `steps` (a list of `{title, detail}`) and `explanation`.

## Page: `frontend/src/concepts/Csrf.jsx`
1. **The trap.** The bank (balance 1,000) beside evil.example ("Claim your prize"). Pressing the button runs the simulation, and the balance drops by 500 if it works. Include "Reset".
2. **The forged request.** Show `request` in a `query` block with the cookie line highlighted.
3. **Defenses.** Toggles for method, SameSite and token, and the `steps` list.
4. **Lesson.** Never change data on `GET`; set SameSite and use tokens. XSS on the same site can defeat both.

Register it as `csrf` in "Web Attacks".

## Acceptance criteria
- [ ] A test covers all 12 combinations. The attack works in exactly 3: `none` with GET, `none` with POST, and `lax` with GET, each without a token.
- [ ] The page makes no request to another origin.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
