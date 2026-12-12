# Task 2: Frontend: make the UI look and feel better

## Goal
Improve the visual quality and usability of CyberLens without changing what each concept teaches. All styles live in `frontend/src/styles.css` (a dark theme built on CSS variables). Components reuse shared classes such as `card`, `explain`, `query`, `btn`, `chips`, `toggle` and `legend`.

## Suggested improvements (pick and prioritise)
1. **Visual check first.** Open every page at desktop width and at about 400px wide, and list anything broken: overflowing monospace text, cramped tables (XOR, SQL users), the TLS diagram on narrow screens.
2. **Typography and spacing.** Use a consistent type scale for headings, body and monospace text, and even vertical rhythm between cards.
3. **Navigation.**
   - Highlight the active concept more clearly.
   - Use a collapsible sidebar on mobile.
   - Add a deep link per concept (for example `#rsa` in the URL hash) so refreshing keeps the current page.
   - Add "Next concept →" at the bottom of each page.
4. **Feedback states.**
   - Show a subtle loading indicator while `useApi` is fetching.
   - Display errors consistently across pages.
   - Don't let the layout jump when data first arrives.
5. **Motion.**
   - Add small transitions to the bit grids, frequency bars and RSA step reveals.
   - Respect `prefers-reduced-motion`.
6. **Accessibility.**
   - Check colour contrast of the `--accent`, `--danger` and `--ok` colours on the dark background.
   - Add visible focus rings and keyboard support for the toggle and chip buttons.
   - Make sure meaning isn't conveyed by colour alone (for example, add a label next to the red SQL segments).
7. **Optional:** a light theme toggle that uses the existing CSS variables.

## Constraints
- Don't add a UI framework or component library. Keep plain CSS and React.
- Keep the XSS preview iframes `sandbox=""` (scripts disabled).
- Don't change backend response shapes for this task.

## Acceptance criteria
- [ ] Before and after screenshots of at least 3 pages, at desktop and mobile widths.
- [ ] No horizontal scrolling on any page at 400px wide.
- [ ] All interactive controls can be reached and used with the keyboard.
- [ ] `npm run build` succeeds.
