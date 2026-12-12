# Task 13: Final quiz

**Phase 2. Needs:** task 5.

## Goal
A 10-question quiz at the end of the learning path. Every answer gives an explanation, and the result tells the learner **what to revisit**.

## Content: `backend/quiz_questions.json`
Write at least 30 questions: 3 or more for each of the nine original concepts, and more for new concepts that exist by then.
```json
{
  "id": "hash-avalanche", "concept": "hash", "difficulty": 1,
  "question": "You change one letter of a message. About how many of the 256 SHA-256 output bits flip?",
  "options": ["1", "8", "About 128", "All 256"],
  "answer": 2,
  "explanation": "About half the bits flip, so similar inputs give unrelated hashes."
}
```
- `concept` matches an id in `CONCEPTS`. `difficulty` is 1 to 3.
- Use four options with one clearly correct answer. Test understanding, not trivia, and make wrong options common misconceptions (for example, "A JWT payload is encrypted").
- At least 8 questions should be scenarios: "Which line of this query came from the attacker?"
- An optional `code` field shows a monospace block.

## Backend: `backend/quiz.py`
- `GET /api/quiz?count=10&concepts=hash,rsa`: random questions **without `answer` or `explanation`**. `count` is 1 to 20. `concepts` is optional, and unknown ids return a 400. Without a filter, cover as many concepts as possible before repeating one.
- `POST /api/quiz/check` with `{ "questionId", "choice" }`: returns `correct`, `answer`, `explanation` and `concept`. `choice` is 0 to 3, and an unknown question returns a 404.

Shuffling options would change the index, so keep the stored order and spread the correct positions evenly in the file.

## Page: `frontend/src/quiz/Quiz.jsx`
1. **Start:** choose a full quiz or specific topics.
2. **Question:** one at a time with progress. After answering, lock the options and show the explanation and "Next".
3. **Result:** score, a bar per topic, the questions missed, "Practice weak topics" (a new quiz with only those concepts) and "Try again".
4. Link each missed topic to its page: pass an `onNavigate` prop (`setActive`) from `App.jsx`.

Register it as `quiz` in a "Test yourself" group, last in the sidebar.

## Acceptance criteria
- [ ] Tests validate the whole question file: unique ids, known concepts, four different options and a valid answer.
- [ ] `GET /api/quiz` never contains `answer` or `explanation`.
- [ ] "Practice weak topics" asks only about the missed concepts.
- [ ] The quiz works with the keyboard, and correct and wrong aren't shown by color alone.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
