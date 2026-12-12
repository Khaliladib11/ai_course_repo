# Task 3: Research: how should we deploy CyberLens?

> **Update from [PLAN.md](PLAN.md):** the app will later get a small SQLite database (task 14), so the host also needs a persistent disk, or the plan must switch to hosted Postgres. Include that, and its cost, in the comparison. You still only research it here.

## Goal
Research and recommend how to deploy the app. **This is research only:** don't deploy anything or create cloud resources. The deliverable is a short write-up, `tasks/task3-findings.md`.

## What we're deploying
- **Frontend:** a static Vite build (`npm run build` produces `frontend/dist/`).
- **Backend:** a stateless FastAPI app (`backend/main.py`) with no database, no secrets and only the standard library plus FastAPI and uvicorn.
- In development, Vite proxies `/api` to the backend. In production, something has to provide the same `/api` routing, or the frontend must call a separate API origin, which means configuring CORS in `main.py` (it currently allows only localhost).

## Questions to answer
1. **Architecture options.** Compare at least these:
   - **A. Single container:** FastAPI serves the built `dist/` as static files and `/api` (one Dockerfile, one service).
   - **B. Split:** static frontend on a CDN or static host, with the backend as a separate service.
   - **C. Serverless:** the API as functions (for example Cloudflare Workers with Python, AWS Lambda through Mangum, Vercel Python functions).
2. **Hosting candidates.** For each option, list 2 or 3 concrete platforms (for example Render, Fly.io, Railway, Google Cloud Run, Cloudflare Pages + Workers, Vercel, Netlify, a small VPS). Note:
   - free tier and cost at low traffic
   - cold-start behaviour
   - custom domain and HTTPS
   - deploy from Git
3. **Production concerns.**
   - CORS and the origin setup.
   - Rate limiting: some endpoints do CPU work, such as RSA, and PBKDF2 if Task 1 lands.
   - Request size limits.
   - Security headers. The app teaches CSP, so it should set one.
   - Health check: `GET /api/health` already exists.
   - Logging.
4. **CI/CD.** Decide whether a simple GitHub Actions workflow should build the frontend and deploy on push to `main`, and what it would need.
5. **Effort and risk.** Estimate rough setup time for each option and list what could go wrong.

## Deliverable
`tasks/task3-findings.md`, containing:
- a comparison table of the options and platforms
- a recommendation with reasoning (cheapest and simplest path for an educational app with low traffic)
- a list of code changes the chosen option needs (for example a Dockerfile, static file mounting in FastAPI, CORS configuration through an environment variable, a `start` command)
- links to the docs you used

## Out of scope
Actually deploying, buying a domain, or adding a database or authentication.
