# Task 20: Final review

**Needs:** every other task. Run it before the public launch in task 19 if possible, then repeat the smoke test after it.

**Who:** a reviewer that didn't build any of the tasks. The owner asked for the planning agent (Claude) to do it. In a new session, start with: "Read tasks/PLAN.md, then do tasks/task20.md."

## Goal
Judge whether the finished app matches the plan and is ready for real users. **Review only:** report problems, and fix them only if the owner asks.

## Steps
1. **Don't trust the ticks.** Check every acceptance criterion in tasks 1 to 19 yourself, and record the command or the page that proves it.
2. Run the standard checks in [PLAN.md](PLAN.md) from a fresh clone.
3. Use the app like a learner, at desktop width and at 400px: open every concept, finish every game, take the quiz, save progress, reload, then delete your data.
4. **Check the teaching.** Verify the facts, the quiz answers and the explanations. A wrong answer in the quiz is a serious problem.
5. **Check the safety rules:** SQL injection is still simulated, XSS previews still use `sandbox=""`, answers don't leak from `GET` responses, and one player can't reach another's data.
6. Run the `security-reviewer` and `frontend-reviewer` agents on the whole app, and confirm their findings before reporting them.
7. Check that `README.md`, `API.md` and `CLAUDE.md` match the code.

## Deliverable: `tasks/final-review.md`
- **Verdict:** ready, ready after fixes, or not ready, with the main reason.
- A table of tasks 1 to 19: pass, partial or fail, with evidence.
- Problems, most serious first: where, what happens, and the suggested fix.
- Anything that couldn't be checked, and why.
