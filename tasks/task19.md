# Task 19: Deploy

**Phase 4. Needs:** tasks 3, 17 and 18.

## Before you start
**Get the owner's explicit approval** for the platform, the monthly cost, the region and the domain. The owner creates the account and adds the payment method. Never put tokens in the repository or in chat.

## What the host must offer
- Runs a Docker image with HTTPS and deploys from GitHub.
- **A persistent disk.** SQLite loses its data without one. For example, Render's free web services lose local files when they spin down, and its free Postgres databases expire after 30 days. Check current limits before choosing.
- One running instance. SQLite on a disk can't be shared by several.

If the owner wants free hosting without a disk, stop and choose together: external Postgres (changes task 14), or launching without saved progress.

## Steps
1. Write the platform's config file, with the volume at `/data`, `COOKIE_SECURE=1` and the health check at `/api/health`.
2. Deploy, then run the smoke test below.
3. Deploy automatically from `main` only after CI passes.
4. Set up daily database backups, kept for 7 days, using SQLite's backup command instead of copying the live file. **Restore one** to prove it works.
5. Set up an uptime check on `/api/health`.
6. Write `docs/deployment.md`: how to deploy, roll back, read logs, and restore a backup.

## Smoke test
- [ ] HTTP redirects to HTTPS, and the security headers are present.
- [ ] Every page, game and the quiz load with no console errors.
- [ ] Progress survives a redeploy.
- [ ] The cookie is `Secure` and `HttpOnly`.
- [ ] The rate limit returns a 429, and uses the visitor's IP, not the proxy's.
- [ ] `/docs` isn't public.
- [ ] Rolling back to the previous version works.
