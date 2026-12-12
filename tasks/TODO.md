# TODO

## [x] Task 1: Backend: key-stretching endpoint ([task1.md](task1.md))
**Goal:** Add `POST /api/kdf`, which compares a fast SHA-256 hash with slow PBKDF2 hashing, to show why password hashes should be slow.
- [x] Add the request model (password, iterations from 1 to 1,000,000, optional hex salt)
- [x] Compute SHA-256 and PBKDF2 using only the standard library, and time both
- [x] Return the salt, both hashes, the timings, the slowdown and the attacker guess rates
- [x] Return a 400 response for an invalid salt and a 422 response for iterations out of range
- [x] Test it with curl and check it appears at `/docs`

## [ ] Task 2: Frontend: make the UI look better ([task2.md](task2.md))
**Goal:** Make the visuals and usability better without changing what each concept teaches (plain CSS and React, no UI library).
- [ ] Check every page at desktop width and at 400px wide, and list what's broken
- [ ] Make fonts and spacing consistent
- [ ] Improve navigation: highlight the active page, add a sidebar for mobile, a link for each concept and "Next concept →"
- [ ] Add loading and error states, and stop the layout jumping when data arrives
- [ ] Add small animations that respect `prefers-reduced-motion`
- [ ] Improve accessibility: contrast, focus rings, keyboard support, and meaning not shown by colour alone
- [ ] Take before and after screenshots and make sure `npm run build` passes

## [x] Task 3: Research: deployment ([task3.md](task3.md))
**Goal:** Research and recommend how to deploy CyberLens, without deploying anything, and write the results in `task3-findings.md`.
- [x] Compare the options: one container, frontend and backend hosted separately, and serverless
- [x] Compare 2 or 3 hosting platforms for each option (cost, cold starts, HTTPS, deploy from Git)
- [x] Cover production concerns: CORS, rate limiting, request size limits, security headers and CSP, health check, logging
- [x] Sketch a CI/CD setup (GitHub Actions)
- [x] Write the recommendation and the list of code changes it needs

---

# Expansion plan

Read [PLAN.md](PLAN.md) first: it has the decisions, the order and the rules for agents. `[ ]` is open, `[~]` is in progress and `[x]` is done. Steps and acceptance criteria are in each task file. Tasks 1 to 3 above are part of the plan; do tasks 4 and 5 before tasks 1 and 2.

## Phase 0: Foundation
- [x] [Task 4](task4.md): Clean up the repository
- [x] [Task 5](task5.md): Add tests and fix known bugs (needs 4)

## Phase 1: Concepts and UI
- Tasks 1 and 2 above (need 5)
- [x] [Task 6](task6.md): Key stretching page (needs 1, 5)
- [x] [Task 7](task7.md): Two-factor codes (needs 5)
- [x] [Task 8](task8.md): Cross-site request forgery (needs 5)

## Phase 2: Games and quiz
- [x] [Task 9](task9.md): Game framework and Caesar Cracker (needs 5)
- [ ] [Task 10](task10.md): Break the Key (needs 9)
- [ ] [Task 11](task11.md): Phish or Legit? (needs 9)
- [ ] [Task 12](task12.md): SQL Injection Escape Room (needs 9)
- [ ] [Task 13](task13.md): Final quiz (needs 5)

## Phase 3: Database
- [x] [Task 14](task14.md): Database and anonymous players (needs 5)
- [ ] [Task 15](task15.md): Save progress (needs 9, 14)
- [ ] [Task 16](task16.md): Quiz scores and leaderboard (needs 13, 14)

## Phase 4: Deployment
- Task 3 above (research, any time)
- [ ] [Task 17](task17.md): Production build (needs 14)
- [ ] [Task 18](task18.md): Continuous integration (needs 17)
- [ ] [Task 19](task19.md): Deploy (needs 3, 17, 18)

## Final review
- [ ] [Task 20](task20.md): Independent review of everything (needs all other tasks)
