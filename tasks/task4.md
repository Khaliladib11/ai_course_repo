# Task 4: Foundation: clean up the repository

**Phase 0. Needs:** nothing. Run it alone: it changes thousands of tracked files.

## Goal
Git tracks about 3,300 files, but only about 30 are source. `frontend/node_modules`, `backend/.venv` and `frontend/dist` are committed, which slows down diffs, reviews and builds, and breaks on other machines.

## Steps
1. Extend `.gitignore` (it contains only `screenshots/` today) with: `node_modules/`, `.venv/`, `dist/`, `__pycache__/`, `.pytest_cache/`, `.env`, `.env.*`, `!.env.example`, `.DS_Store`, `*.db`, `*.db-shm`, `*.db-wal`, `claude-commands.log`.
2. Stop tracking the generated folders. `--cached` keeps the files on disk:
   ```bash
   git rm -r -q --cached frontend/node_modules frontend/dist backend/.venv
   ```
3. Pin `backend/requirements.txt` to the installed versions: `fastapi==0.128.8` and `uvicorn==0.39.0`. FastAPI 0.129.0 dropped Python 3.9.
4. Ask the owner about these files:
   - `permission-test-secret.txt` is tracked. Don't open it. Ask whether it can be removed, and whether it ever held a real secret.
   - `API.md`, `local.sh`, `.agents/`, `.claude/agents/`, `.claude/skills/` and `skills-lock.json` are untracked. Other tasks rely on `API.md` and the reviewer agents, so recommend committing them.

## Out of scope
Rewriting Git history. Old files stay in past commits, which is fine unless one held a real secret.

## Acceptance criteria
- [ ] `git ls-files | grep -E 'node_modules|\.venv|/dist/'` prints nothing.
- [ ] `frontend/node_modules` and `backend/.venv` still exist on disk.
- [ ] `./local.sh` starts both servers.
- [ ] In a fresh clone, the README steps work.
