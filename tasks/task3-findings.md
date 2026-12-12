# Task 3 findings: how to deploy CyberLens

Research only. Nothing was deployed and no accounts were created. **All prices and limits were checked on 2026-12-12** against the linked pages. Prices are in USD unless marked, and exclude tax.

## TL;DR

Use **option A, a single container**, on **Render**: a **Starter web service ($7/month)** with a **1 GB persistent disk ($0.25/month)**, so about **$7.25/month**. It builds the `Dockerfile` from GitHub, deploys only **after CI checks pass**, and keeps no deploy token in GitHub. **Fly.io** is the cheapest fallback (about **$2.50/month**) if you're fine adding a deploy token to GitHub Actions.

Free tiers don't fit once task 14 adds SQLite: they either have no persistent disk or put the app to sleep.

## What changes because of task 14

Task 14 stores player data in **SQLite on a local file** (`DATABASE_PATH`). So the host must offer:

- a **persistent disk** that survives redeploys and restarts,
- exactly **one running instance**, because a SQLite file on a disk can't be shared,
- a way to back up that file (task 19 asks for daily backups, kept for 7 days).

That rules out every serverless option, and every free web tier we found, unless you switch D3 to hosted Postgres.

## 1. Architecture options

| | A. Single container | B. Split | C. Serverless |
|---|---|---|---|
| Shape | FastAPI serves `dist/` and `/api` from one image | Static host for `dist/`, API as a separate service | API as functions, static files on the same platform |
| Origin | **Same origin**: no CORS, simple cookies | Two origins unless the static host rewrites `/api` | Usually same origin through platform routing |
| SQLite (task 14) | Works with a volume | Works on the API side with a volume | **Doesn't work**: no persistent local disk; needs D1, Postgres or similar |
| Moving parts | 1 service, 1 Dockerfile | 2 services, 2 deploys, CORS or a rewrite | Platform-specific adapter and config |
| Matches PLAN.md | **Yes (D4)** | No | No (breaks D3) |
| Setup time | **2-4 h** (task 17 does most of it) | 3-5 h | 4-8 h, plus rewriting the database layer |

**Option B** gains little here. The frontend is small, and splitting it brings back CORS and makes the task 14 cookie cross-site (`SameSite=None`) unless the static host proxies `/api`.

**Option C** fails D3 and D6:
- **Vercel** Python functions only offer **Python 3.12, 3.13 and 3.14**, with no persistent disk ([Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)). The code would still run on 3.12, but it wouldn't match the local 3.9.
- **Cloudflare Python Workers** became generally available on 2026-09-21 and support FastAPI ([Cloudflare blog](https://blog.cloudflare.com/python-workers-ga/), [Python Workers docs](https://developers.cloudflare.com/workers/languages/python/)). Storage is **D1** or Durable Objects, not a stdlib `sqlite3` file, so task 14 would change. The free plan allows **10 ms of CPU per invocation** ([Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/)), which a PBKDF2 request at high iteration counts will exceed.
- **AWS Lambda + Mangum**: the free tier has 1M requests and 400,000 GB-seconds a month ([Lambda pricing](https://aws.amazon.com/lambda/pricing/)). Lambda has no persistent local disk, and you'd still need API Gateway, a static host and IAM setup.

## 2. Hosting candidates

### Option A: single container (recommended shape)

| Platform | Cheapest setup that keeps SQLite | Free tier | Cold start | HTTPS and domain | Deploy from Git |
|---|---|---|---|---|---|
| **Render** | **Starter $7/mo** (512 MB) + disk **$0.25/GB-mo** ≈ **$7.25** ([pricing](https://render.com/pricing)) | Free web service: **no disk**, ephemeral filesystem, **spins down after 15 min**, about **1 min** to wake, 750 h/month ([free docs](https://render.com/docs/free)) | None on paid plans | Automatic certificates, HTTP→HTTPS redirect ([static sites](https://render.com/docs/static-sites)); custom domains on the web service | Yes: builds a `Dockerfile` ([web services](https://render.com/docs/web-services)); auto-deploy **"After CI Checks Pass"** ([deploys](https://render.com/docs/deploys)) |
| **Fly.io** | shared-cpu-1x 256 MB **$2.19/mo** + volume **$0.15/GB-mo** ≈ **$2.35** (512 MB: $3.69) ([pricing](https://docs.fly.io/about/pricing)) | **$1** of credit, no card; after adding a card, **$5 of usage each month** ([pricing](https://docs.fly.io/about/pricing)) | Optional auto-stop: about **2 s+** from stopped, a few hundred ms from suspended ([autostop](https://docs.fly.io/launch/autostop-autostart)) | Shared IPv4/IPv6 free; first 10 single-hostname certificates free ([pricing](https://docs.fly.io/about/pricing)) | Through **GitHub Actions** with `flyctl deploy` and a `FLY_API_TOKEN` secret ([CD guide](https://docs.fly.io/launch/continuous-deployment-with-github-actions)) |
| **Railway** | **Hobby $5/mo** including $5 of usage; RAM about $10/GB-mo, CPU about $20/vCPU-mo, volumes about $0.15/GB-mo; 5 GB volume limit ([pricing](https://railway.com/pricing), [plans](https://docs.railway.com/reference/pricing/plans)) | Free plan: $5 usage/month, 0.5 GB RAM, **0.5 GB volume**, app **sleeps** after 5-10 min idle ([plans](https://docs.railway.com/reference/pricing/plans), [app sleeping](https://docs.railway.com/reference/app-sleeping)) | Hobby is always on; a free-plan wake may return a 502 on the first request | Not checked | Yes: uses a root `Dockerfile` ([Dockerfiles](https://docs.railway.com/guides/dockerfiles)); **"Wait for CI"** option ([autodeploys](https://docs.railway.com/guides/github-autodeploys)) |
| Small VPS (Hetzner) | From **€5.49/mo** ([Hetzner Cloud](https://www.hetzner.com/cloud)) | None | None | You set it up (Caddy, Let's Encrypt) | You build it (Actions + SSH) |

Notes:
- **Render disks:** attaching a disk turns off **zero-downtime deploys** (a few seconds of downtime on each deploy) and limits you to **one instance**. Render takes a **daily snapshot, kept for 7 days** ([disks](https://render.com/docs/disks)). Snapshots restore all or nothing, so task 19 should still take its own `sqlite3` backups.
- **Fly volumes** live on one server, aren't replicated, and get daily snapshots kept **5 days by default** (configurable from 1 to 60). Fly recommends at least two volumes per app and warns that one is a risk of downtime and data loss ([volumes](https://docs.fly.io/volumes/overview)). For an educational app with its own backups, one is acceptable.
- **Railway volumes:** one per service, **no replicas**, brief downtime on redeploy, backups supported ([volumes](https://docs.railway.com/reference/volumes)). Railway's always-on cost for a 512 MB service is probably a little over the included $5. That's an estimate, not a quote.
- **Google Cloud Run** was left out of option A. It can't mount a block disk, and its Cloud Storage FUSE mount "does not provide concurrency control for multiple writes (file locking)" ([volume mounts](https://docs.cloud.google.com/run/docs/configuring/services/cloud-storage-volume-mounts)), which SQLite needs. Free-tier figures (180,000 vCPU-seconds and 2M requests a month) appear only in search snippets of [the pricing page](https://cloud.google.com/run/pricing); **I couldn't load the page itself to confirm them**.

### Option B: split

| Frontend host | Free tier | API host |
|---|---|---|
| **Cloudflare Pages** | 500 builds/month, 20,000 files, 25 MiB per file, 100 custom domains ([limits](https://developers.cloudflare.com/pages/platform/limits/)) | Any option-A host above, with the same disk cost |
| **Render static site** | Free to deploy; uses the workspace's included bandwidth, amount not listed; automatic HTTPS ([static sites](https://render.com/docs/static-sites)) | Render web service + disk |
| Netlify | Not checked | — |

The API cost is the same as option A, so splitting saves nothing. It adds a second deploy and CORS.

### Option C: serverless

| Platform | Free tier | Persistent SQLite file? |
|---|---|---|
| Cloudflare Workers (Python) | 100,000 requests/day, 10 ms CPU per invocation; paid from $5/month ([pricing](https://developers.cloudflare.com/workers/platform/pricing/)) | No (D1 instead) |
| Vercel (Python) | Not checked | No |
| AWS Lambda + Mangum | 1M requests, 400,000 GB-s per month ([pricing](https://aws.amazon.com/lambda/pricing/)) | No |

### If the owner insists on free

- **Railway Free** is the only free tier we found with a volume (0.5 GB), but the app **sleeps**, and **the docs don't say whether the volume survives sleeping** (unverified). It isn't meant for production.
- **Render Free + hosted Postgres**: Render's free Postgres **expires after 30 days**, with a 14-day grace period ([free docs](https://render.com/docs/free)), and paid Postgres starts at **$6/month** ([pricing](https://render.com/pricing)). That costs about the same as the disk and means rewriting task 14 for Postgres, so it isn't worth it.
- **Launch without saved progress** on Render Free, and accept the 1-minute cold start.

## 3. Production concerns

| Concern | What to do | Where |
|---|---|---|
| **CORS and origin** | Option A is **same origin**, so production needs no CORS. Keep the localhost rule only when `FRONTEND_DIST` is unset (development). | task 17 |
| **Rate limiting** | In-memory per-IP limiter: 120/min in general, 20/min for `/api/kdf` and `POST /api/me`, with a 429 and `Retry-After`. Run **one worker**: Uvicorn's `--workers` defaults to `$WEB_CONCURRENCY` or 1 ([Uvicorn settings](https://uvicorn.dev/settings/)). `/api/rsa` and `/api/kdf` (PBKDF2) do the most CPU work. | task 17 |
| **Client IP behind the proxy** | Uvicorn trusts `X-Forwarded-For` only from `--forwarded-allow-ips`, which defaults to 127.0.0.1 ([Uvicorn settings](https://uvicorn.dev/settings/)). Set it to the host's proxy. On Fly, read `Fly-Client-IP` ([request headers](https://docs.fly.io/networking/request-headers)). **I couldn't confirm Render's client-IP header or proxy range**; check it before task 19. | tasks 17, 19 |
| **Request size** | Reject bodies over **64 KB** with a 413 in middleware. Pydantic `max_length` limits stay as they are. | task 17 |
| **Security headers** | CSP from task 17 (`default-src 'self'; ... frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`. Check the XSS page's `srcdoc` previews still render. Turn off `/docs` in production, because it loads scripts from a CDN. | task 17 |
| **HTTPS** | The host terminates TLS. Set `COOKIE_SECURE=1`. | task 19 |
| **Health check** | `GET /api/health` exists. Task 17 adds a trivial DB query and a 503 on failure. Point the platform's health check at it. | tasks 17, 19 |
| **Logging** | One line per request (method, path, status, duration) to stdout. All three hosts collect stdout. Never log bodies, cookies or tokens. | task 17 |
| **Backups** | Daily `sqlite3` `.backup` (online backup API) to a second location, kept 7 days. The host's disk snapshots are a second layer, not a replacement. | task 19 |

## 4. CI/CD

Yes, use GitHub Actions, as task 18 describes:

1. **`ci.yml`** on every pull request and push to `main`: pytest on Python 3.9 and on the Dockerfile's Python version, `npm ci && npm run build` on Node 22, then build the image and wait for `/api/health` to return 200. Use `permissions: contents: read` and **no secrets**.
2. **Deploy:**
   - **Render (recommended):** connect the repo in the dashboard and set auto-deploy to **"After CI Checks Pass"** ([deploys](https://render.com/docs/deploys)). The workflow needs no deploy token.
   - **Railway:** the same idea with **"Wait for CI"** ([autodeploys](https://docs.railway.com/guides/github-autodeploys)).
   - **Fly.io:** add a `deploy` job that needs the CI jobs, runs `flyctl deploy --remote-only` and uses a `FLY_API_TOKEN` deploy-token secret ([CD guide](https://docs.fly.io/launch/continuous-deployment-with-github-actions)). The owner adds the secret; it never goes in the repo.

## 5. Effort and risk

| Option / host | Setup time (after task 17) | Main risks |
|---|---|---|
| **A on Render** | **1-2 h** | A few seconds of downtime per deploy (disk); client-IP header unconfirmed; $7.25/month even when idle |
| A on Fly.io | 2-3 h | Deploy token to manage; one volume per machine with no replication; free allowance may change |
| A on Railway | 1-2 h | Usage-based bill is harder to predict; 5 GB volume limit on Hobby |
| A on a VPS | 4-6 h, plus upkeep | You patch the OS, run TLS and backups yourself |
| B (split) | +1-2 h over A | CORS and cross-site cookie mistakes; two deploys drift apart |
| C (serverless) | 4-8 h, plus a DB rewrite | Breaks D3 and D6; CPU limits on PBKDF2; vendor-specific code |

What can go wrong with any of them:
- The SQLite file ends up on the **ephemeral** filesystem instead of the volume, so data disappears on the next deploy. Task 19's smoke test checks this.
- More than one worker or instance splits the rate limiter and can corrupt locking.
- A too-strict CSP breaks the XSS previews or Vite's assets.
- Trusting `X-Forwarded-For` from everyone lets clients dodge the rate limit.

## Recommendation

Go with **option A (one container) on Render**: a **Starter web service** with a **1 GB disk mounted at `/data`**, about **$7.25/month**.

- It matches PLAN.md: D3 (SQLite file), D4 (one container) and D6 (the Dockerfile can use any Python ≥ 3.9 that FastAPI 0.128.8 supports).
- It's the simplest path from Git: Render builds the `Dockerfile` and deploys only after the task 18 checks pass, with **no deploy token** in GitHub.
- There's no cold start, HTTPS is automatic, and daily disk snapshots are a safety net under task 19's own backups.

**Fallback: Fly.io** at about **$2.35-3.85/month**, possibly covered by its $5 monthly usage allowance. Choose it if cost matters more than the extra GitHub secret.

The owner approves the platform, cost, region and domain in task 19.

## Code changes the recommendation needs

Most of these are already scoped in tasks 14, 17, 18 and 19.

1. **`backend/main.py`** (task 17):
   - When `FRONTEND_DIST` is set, mount `StaticFiles(directory=FRONTEND_DIST, html=True)` at `/` **after** all `/api` routes, with an SPA fallback to `index.html`. Unknown `/api/*` paths still return a JSON 404.
   - Add CORS only when `FRONTEND_DIST` is unset.
   - When in production, pass `docs_url=None, redoc_url=None, openapi_url=None`.
2. **Middleware** (task 17): security headers and CSP, a 64 KB body limit (413), an in-memory per-IP rate limit (429 + `Retry-After`), and request logging.
3. **`backend/db.py`** (task 14): read `DATABASE_PATH`, set to `/data/cyberlens.db` in the container.
4. **`/api/health`** (task 17): run `SELECT 1` and return a 503 on failure.
5. **`Dockerfile`** (task 17), with two stages:
   - `node:22` runs `npm ci && npm run build`.
   - `python:3.x-slim` copies `backend/` and `dist/`, installs `requirements.txt`, uses a non-root user and a `/data` directory.
   - Start command: `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips <host proxy>`.
   - Render sets `PORT` (default **10000**) ([web services](https://render.com/docs/web-services)).
6. **`.dockerignore`**: `node_modules`, `.venv`, `*.db*`, `.git`, `tasks/`, `screenshots/`.
7. **`.env.example`**: `PORT`, `DATABASE_PATH`, `COOKIE_SECURE`, `FRONTEND_DIST`, `FORWARDED_ALLOW_IPS`.
8. **`.github/workflows/ci.yml`** and Dependabot config, ignoring FastAPI ≥ 0.129 (task 18).
9. **`render.yaml`** (task 19):
   - one Docker web service, plan `starter`, `healthCheckPath: /api/health`
   - a 1 GB disk at `/data`
   - `COOKIE_SECURE=1`, `DATABASE_PATH=/data/cyberlens.db`, `FRONTEND_DIST=/app/dist`
   - auto-deploy after CI checks pass
10. **Backup job and `docs/deployment.md`** (task 19).

## Couldn't verify

- Cloud Run's free-tier numbers: the pricing page wouldn't load, and the figures come from search snippets only.
- Render's client-IP header and proxy IP range, for `--forwarded-allow-ips`.
- Whether Railway Free volumes survive app sleep.
- Hetzner's specs for the €5.49 plan (the page showed only the price), and Netlify's and Vercel's free-tier limits.
- The Python version Cloudflare Python Workers run.

## Docs used (checked 2026-12-12)

- Render: [pricing](https://render.com/pricing), [free](https://render.com/docs/free), [disks](https://render.com/docs/disks), [deploys](https://render.com/docs/deploys), [web services](https://render.com/docs/web-services), [static sites](https://render.com/docs/static-sites)
- Fly.io: [pricing](https://docs.fly.io/about/pricing), [volumes](https://docs.fly.io/volumes/overview), [autostop](https://docs.fly.io/launch/autostop-autostart), [GitHub Actions](https://docs.fly.io/launch/continuous-deployment-with-github-actions), [request headers](https://docs.fly.io/networking/request-headers)
- Railway: [pricing](https://railway.com/pricing), [plans](https://docs.railway.com/reference/pricing/plans), [volumes](https://docs.railway.com/reference/volumes), [app sleeping](https://docs.railway.com/reference/app-sleeping), [autodeploys](https://docs.railway.com/guides/github-autodeploys), [Dockerfiles](https://docs.railway.com/guides/dockerfiles)
- Google Cloud Run: [pricing](https://cloud.google.com/run/pricing), [Cloud Storage volume mounts](https://docs.cloud.google.com/run/docs/configuring/services/cloud-storage-volume-mounts)
- Cloudflare: [Python Workers](https://developers.cloudflare.com/workers/languages/python/), [Python Workers GA](https://blog.cloudflare.com/python-workers-ga/), [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [Pages limits](https://developers.cloudflare.com/pages/platform/limits/)
- Vercel: [Python runtime](https://vercel.com/docs/functions/runtimes/python)
- AWS: [Lambda pricing](https://aws.amazon.com/lambda/pricing/)
- Hetzner: [Cloud](https://www.hetzner.com/cloud)
- Uvicorn: [settings](https://uvicorn.dev/settings/)
