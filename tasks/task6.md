# Task 6: Concept page: key stretching

**Phase 1. Needs:** tasks 1 and 5.

## Goal
Build the page for `POST /api/kdf` from [task 1](task1.md). The learner should see that **a slow hash barely affects one login but ruins an attacker's guessing speed**.

## Page: `frontend/src/concepts/Kdf.jsx`
1. **Hash it once, or a million times.** A password input and an iterations slider on a log scale (1 to 1,000,000). Show both hashes and both times.
2. **You compared with the attacker.** Time per login for you, guesses per second for the attacker, and `slowdown` in large text.
3. **Time to crack.** For 10 billion candidate passwords, show the time with SHA-256 and with the chosen iterations.
4. **What to use.** Argon2id, scrypt or bcrypt through a maintained library, or PBKDF2 with a high iteration count. Check current numbers in the OWASP Password Storage Cheat Sheet.

## Notes
- Use `useApi` with a delay of at least 400 ms: requests are slow at the top of the range.
- Send the returned salt back, so the hash changes only when the learner changes something. Add a "New salt" button.
- Move `human()` from `Passwords.jsx` into `frontend/src/format.js` and use it in both pages.
- Register it in `CONCEPTS` as `kdf` in "Authentication", after `pw`.

## Acceptance criteria
- [ ] Moving the slider up increases the time and lowers the attacker's speed.
- [ ] Dragging the slider sends one request when it stops, not one per step.
- [ ] The Password page works as before.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
