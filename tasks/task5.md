# Task 5: Foundation: add tests and fix known bugs

**Phase 0. Needs:** task 4.

## Goal
Give later tasks a safety net, and fix the inputs that already cause a 500 or wrong output.

## Steps
1. Create `backend/requirements-dev.txt` with `-r requirements.txt`, `pytest` and `httpx` (needed by FastAPI's `TestClient`). Pin versions that install on Python 3.9.
2. Create `backend/tests/conftest.py` with a `client` fixture.
3. Write at least one success test and one invalid-input test for every endpoint that takes input, and a success test for `/api/tls` and `/api/health`.
4. Fix these bugs, writing the failing test first:

| Input | Today | Expected |
|---|---|---|
| `/api/rsa` with `p=2, q=3` (either order) | 500 | 400 "These primes are too small: no valid public exponent exists" |
| `/api/jwt/verify` with `é` in the signature | 500 | 200 with `valid: false` |
| `/api/xor` with an emoji | Bits are cut to 8, so they don't match `hex` | XOR the UTF-8 **bytes**, one row per byte |

5. For XOR, keep the response fields. Every `hex` must be two digits. For a byte that isn't printable ASCII, show `\xNN` in `char`, `keyChar` and `back`. Check that `Symmetric.jsx` still renders.
6. In `frontend/src/api.js`:
   - Handle responses that aren't JSON. Today a plain-text 500 shows a confusing parse error; show "Something went wrong on the server" instead.
   - Add an optional third argument: `api(path, body, method)`. Existing calls must behave the same. Task 14 needs it for `DELETE`.
7. Remove the two fixed "Known issue" notes from `API.md`, update its XOR section, and add the test command to `CLAUDE.md`, which says there is no test suite.

## Acceptance criteria
- [ ] `cd backend && .venv/bin/python -m pytest -q` passes.
- [ ] None of the inputs in the table returns a 500.
- [ ] Printable ASCII input to `/api/xor` returns the same response as before.
- [ ] All nine pages still work, and `npm run build` succeeds.
