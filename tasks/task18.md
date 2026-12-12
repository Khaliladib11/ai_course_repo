# Task 18: Continuous integration

**Phase 4. Needs:** task 17.

## Goal
Run the checks on GitHub for every pull request and every push to `main`.

## Steps
Create `.github/workflows/ci.yml` with three jobs:
1. **Backend:** run `pytest` on Python 3.9 (the local version) and on the version in the Dockerfile.
2. **Frontend:** `npm ci` and `npm run build` with Node 22.
3. **Container:** build the image, start it, and wait for `/api/health` to return 200.

- Give the workflow `permissions: contents: read` and no secrets.
- Cache pip and npm downloads, and cancel older runs of the same branch.
- Add Dependabot for pip, npm and GitHub Actions, monthly. It must ignore FastAPI 0.129 and later while Python 3.9 is supported.
- Add a status badge to `README.md`.

Recommend that the owner require these checks before merging to `main`. Don't change the repository settings yourself.

## Acceptance criteria
- [ ] All jobs pass on a pull request.
- [ ] A deliberately broken test makes the workflow fail (try it on a branch, then revert it).
