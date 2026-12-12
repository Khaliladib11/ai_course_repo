# Task 17: Production build

**Phase 4. Needs:** task 14, and the owner's approval of decision D4 in [PLAN.md](PLAN.md). If [task 3](task3.md) recommends something else, follow the owner's choice.

## Goal
One container that serves the frontend and the API safely, tested locally. Nothing is deployed in this task.

## Steps
1. **Serve the frontend.** When `FRONTEND_DIST` is set, FastAPI serves that folder at `/`, after all `/api` routes. Unknown `/api` paths must still return a JSON 404. Development with Vite stays the same.
2. **`Dockerfile`** with two stages: Node builds the frontend, and a slim Python image runs uvicorn. Run as a non-root user, listen on `PORT` (default 8000) and store the database in `/data`. Run **one worker**, because the rate limiter lives in memory. Add a `.dockerignore`.
3. **Security headers** on every response: `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, and `frame-ancestors 'none'` in the CSP. Start from:
   ```text
   default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'
   ```
   The XSS page's `srcdoc` previews inherit this policy and use inline styles, so test that page. `/docs` loads scripts from a CDN: turn it off in production.
4. **Limits.** Reject bodies over 64 KB with a 413. Limit requests per IP in memory: 120 a minute in general, and 20 a minute for `/api/kdf` and `POST /api/me`. Over the limit, return a 429 with `Retry-After`. Trust forwarded IP headers only from the host's proxy.
5. **Settings** through environment variables, listed in `.env.example`: `PORT`, `DATABASE_PATH`, `COOKIE_SECURE`, `FRONTEND_DIST`. Keep the localhost CORS rule for development only.
6. **Health check.** `GET /api/health` also runs a trivial database query and returns a 503 if it fails.
7. **Logs** show the method, path, status and duration, never bodies, cookies or tokens.

## Acceptance criteria
- [ ] After `docker build -t cyberlens .`, running the image with a volume at `/data` serves the whole app on one port.
- [ ] Progress survives replacing the container.
- [ ] Every page, game and the quiz work with no CSP errors in the console.
- [ ] Tests cover the 413, the 429, the headers and the JSON 404.
- [ ] `./local.sh` still works.
