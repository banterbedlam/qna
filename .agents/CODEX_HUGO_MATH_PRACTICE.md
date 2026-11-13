# Implementation brief for Codex — Hugo Math Practice

Build a small, responsive **static Hugo website** for a child to read math word problems on an iPad or laptop, and for a teacher to review answers directly beneath each corresponding question. Implement the actual project, not just a mockup. You may choose the visual design; prioritize legibility, friendly typography, touch-friendly controls, and minimal distractions.

## 1. Scope and approach

- **Framework:** Hugo (current stable version), using Hugo templates, Markdown, ordinary CSS, and small amounts of vanilla JavaScript. No Vue, React, database, server API, or external authentication provider for v1.
- **Content:** **One `.md` file = one question + its answer(s)**. Questions must be easy to add/edit without changing templates or JavaScript.
- **Language:** The exercise website and initial questions are in **English**. Keep wording appropriate for an elementary-school student. Do not label exercises as “LCM” or “GCF” in the student-facing content merely because metadata contains that category.
- **Routes:** Public home or `/exercises/` lists exercise cards; `/login/` is the manually entered teacher login route. Choose a consistent canonical URL structure and ensure `/login` works via normal static-host redirects/trailing-slash behavior where supported.
- **Reading experience:** Display the question, followed *immediately* by its answer section on the same card/article **only when the page-load auth snapshot says logged in**. Do not render all questions and then all answers as two separate lists.
- The site does not need student submission, tracking, versioning, grading, or a content editor in this version.

## 2. Explicit, intentional authentication design

The owner knowingly wants **toy-grade client-side authentication** and accepts that a technically curious child could inspect the bundled JavaScript or HTML and discover the answers. **Do not 'fix' this by adding a backend, hashed-password endpoint, protected hosting, OAuth, server sessions, or expiring tokens.** Never use these credentials for a real service or claim this setup protects secrets.

- Username: `bebek`
- Password: `kwekkwek`
- Credentials are fixed in frontend JavaScript.
- There is **no login button/link anywhere in the public navigation, footer, question cards, or other visible site UI**. A teacher must navigate to `/login` manually.
- On `/login`, display a simple username/password form. On successful validation, write the necessary auth state to `localStorage` under a project-specific key (e.g. `math-practice.teacher-auth`), **without an expiry date**, and navigate to the public exercise page (or reload if already there).
- If credentials are incorrect, show a clear, nonrevealing inline error. Never persist the typed password unnecessarily; store only an auth flag such as the string `true` (the real credential pair remains discoverable in JS by design).
- Auth state is **read once on each page load**, not watched/reactively synchronized. Changes from a different browser tab should **not** alter the current page until the user manually refreshes it. Do not use `storage` listeners, timers, polling, BroadcastChannel, or SPA/reactive auth state updates.
- If the page-load auth snapshot is logged in, show teacher answers directly beneath their corresponding questions and display a **Logout** button at the top-right of the page/header. Otherwise hide all answer sections and the logout control.
- Clicking **Logout** must clear the stored auth state and immediately **refresh the current page**; after that reload, answers are hidden. The immediate reload on logout is explicitly requested, and is an exception to the cross-tab/manual-refresh rule.
- On the login route, if already authenticated, a simple "Already logged in" state with a link back to exercises is fine. Still make the logout control available.
- Ensure answers do not briefly flash on screen to logged-out users during initial loading. Prefer HTML `hidden` on teacher-only blocks, then reveal them based on the single load-time check. A no-JavaScript visitor must never see the answers through normal page presentation (the HTML source can expose them; this is intentionally not secure).
- Keep student-visible HTML/CSS independent of teacher auth as much as practical. The exercise page should remain readable without JavaScript, with answer sections hidden by default.

### Owner's intentionally simple auth explanation in generated HTML

Add an editable **HTML comment** to generated pages, preferably through a dedicated partial such as `layouts/partials/auth-comment.html` (which the owner can edit later). Include the partial in the base layout so the explanation is visible in **View Page Source**, but not in the UI.

Suggested initial comment text (feel free to improve punctuation but preserve the meaning):

```html
<!--
  This website intentionally uses a very simple client-side login.
  That decision was made by the site owner, not by mistake.
  I do not want a complicated authentication system for this small
  educational project. The credentials and answers are not secrets,
  and I accept that someone who inspects the page can find them.
  Please do not treat this pattern as security guidance for real apps.
-->
```

**Do not** put the explanation solely in a developer README: it must also be present as an actual comment in the generated HTML. It should be easy to edit in one dedicated file.

## 3. Markdown content contract

Use Hugo **YAML frontmatter** for structured fields and the Markdown **body for the question**. Answer fields in the *same file* are Markdown strings with optional LaTeX. This avoids fragile parsing of headings inside the Markdown body.

Suggested content file: `content/exercises/003.md`

````markdown
---
title: "Store Deliveries"
weight: 3
topic: "lcm"  # for private metadata/filtering, not automatically shown to child
answer:
  simple: |
    **60 days.**
  detailed: |
    First, find the prime factorizations:

    $$
    \begin{aligned}
    10 &= 2 \times 5 \\
    15 &= 3 \times 5 \\
    20 &= 2^2 \times 5
    \end{aligned}
    $$

    Choose the highest power of each prime:

    $$
    \operatorname{LCM}(10,15,20)=2^2\times3\times5=60
    $$
---

A store receives bottled water every **10 days**, packaged milk every **15 days**,
and snacks every **20 days**.

Today, all three products arrive together.

**How many days will pass before all three deliveries arrive together again?**
````

- Render the Markdown body using Hugo `.Content` as the **question**.
- Render answer Markdown through Hugo's page `.RenderString` so Markdown formatting works for `answer.simple` and `answer.detailed` as well. Use the appropriate rendering context for math support.
- Support math notation in **both the question and answers**. Configure Goldmark math passthrough and use **KaTeX or MathJax** according to current Hugo guidance. Test inline and display LaTeX on iPad Safari as well as desktop browsers. If client-side math rendering is chosen, typeset initially hidden answers once they are revealed (or safely typeset all on load); avoid raw TeX appearing in normal use.
- Disable untrusted raw HTML in Markdown by default; these files are maintained by the site owner, but don't rely on arbitrary HTML being enabled.
- Maintain ordering using `weight`, then a stable secondary sort if necessary.
- Support answer variants as follows:
  1. Both `answer.simple` and `answer.detailed` are nonempty: show **Simple** and **Detailed** tabs within that exercise's answer section, defaulting to Simple.
  2. Only one of those variants is nonempty: render it as a **single simple answer**, without tabs (even if the only supplied variant was `detailed`).
  3. If the frontmatter uses a plain `answer: |` Markdown string instead of an object, render it as a single simple answer, without tabs.
  4. If the answer fields are malformed/unsupported but one obvious answer Markdown string can be recovered, show that as a simple answer; otherwise do not crash or expose raw YAML—show a discreet teacher-only “Answer not provided” message.
  5. Blank/whitespace-only values count as missing.
- Do **not** assume that every question must have two answer versions.
- Do **not** parse questions/answers with string splitting on headings such as `## Answer`.
- Each exercise's tabs must work independently and be accessible via keyboard and touch; inactive panels should not appear visually. Keep a single answer section beneath each question.

## 4. UI and navigation

- Design the visual style yourself. Aim for an inviting, polished, uncluttered school worksheet, **not** a corporate admin dashboard.
- Responsive layout: comfortable on a typical iPad portrait width and laptop screen; touch targets large enough for fingers, mathematical expressions scroll horizontally or wrap gracefully where necessary.
- Include exercise numbering, titles, and readable spacing. Either a card list or question-by-question navigation is acceptable, but prefer a straightforward list for the initial six exercises so the teacher can see question-and-answer pairs one after another.
- Consider a subtle progress indicator or question count, but no requirement for persistence.
- In teacher mode, make answer sections visually distinct yet immediately adjacent to their own question.
- In student mode, reveal **no teacher-only labels, answer text, or topic hint** in the normal UI.
- Header top-right: **Logout** only in logged-in state. Do not create a visible Login link as a counterpart.
- `/login/` should have a functional form, enter-to-submit support, show/hide password optional, clear errors, and a way back to the public exercise page.
- Prefer accessibility: proper form labels, semantic `<main>`/`<article>` headings, visible keyboard focus, adequate contrast, and reduced-motion-friendly transitions.

## 5. Initial exercises

Create the six English word problems as sample content, based on the existing exercise set if it is present in the repository or supplied files. Keep the exact numbers and meaningful details. Their answers must be verified, including actual dates/days of the week when requested. If the original exercises cannot be found, do not fabricate a claim that they were imported; create representative sample exercises and say so in the README.

Preferred initial topics in the existing exercise set, when available:
1. Machine inspections at 6, 8, 12-day intervals, starting October 14, 2026 (ask for the calendar date of the next coincidence).
2. Badminton, basketball, and football practice at 4, 6, 9-day intervals, all on Monday (ask how many days and what weekday for the next coincidence).
3. Store deliveries at 10, 15, 20-day intervals.
4. Equal stationery packages from 48 notebooks, 72 pencils, 96 erasers.
5. Equal maximum-length ribbon cuts from 1.2 m, 1.8 m, 2.4 m without joins or leftovers.
6. Equal donation packages from 36 sardine cans, 60 instant-noodle packages, and 84 UHT milk cartons.

For every exercise, supply a short answer and a correct step-by-step explanation where useful. The student should not see the words "LCM" or "GCF" simply because they are in frontmatter; questions must preserve the thinking challenge.

## 6. Suggested implementation boundaries

- Keep auth code small and isolated (e.g. `assets/js/auth.js`), with obvious config/constants. It may be bundled/minified by Hugo, but does not need obfuscation.
- Keep answer-tab behavior separate from auth code if that makes it cleaner.
- Implement shared exercise rendering in a reusable Hugo partial, used by the public list/single templates as needed.
- For the login page, Hugo can provide a Markdown route such as `content/login.md` with a dedicated layout; it still builds to static HTML.
- Do not store the password in localStorage, store only the agreed persistent logged-in flag. No expiry date, no server auth, no cookies required.
- Be careful about path behavior in Hugo and static hosting: absolute versus relative paths, trailing slashes, and `baseURL`. Prefer Hugo helpers for URLs where useful.
- If the static generator's content model needs small adjustments, choose the simplest documented Hugo-native implementation rather than introducing a preprocessing framework.

## 7. Deliverables

1. Working Hugo project with all necessary layouts, partials, CSS, and JavaScript.
2. Six initial Markdown exercises, each self-contained with question and answer in one file.
3. Login and logout flow as specified.
4. The editable owner-intent HTML comment partial, emitted into generated HTML.
5. A short README with local setup (`hugo server`), production build (`hugo`), deployment notes for static hosting/Nginx, and an example of how to add a new exercise.
6. Confirm which Hugo version/configuration is required for Markdown + LaTeX support, and test the actual build.

## 8. Acceptance checklist (test before calling it complete)

- [ ] A fresh browser visiting the public exercises sees **all questions and no visible answers**, with no login entry point in navigation.
- [ ] Directly visiting `/login/` and entering `bebek` / `kwekkwek` succeeds.
- [ ] Correct login persists across browser restarts thanks to `localStorage` and has no expiry.
- [ ] Incorrect credentials do not authenticate.
- [ ] After login, each exercise's answer appears **directly below that same exercise**, not in a separate answer collection.
- [ ] When both answer variants exist, Simple and Detailed tabs work independently per exercise; with only one or an invalid section structure, a single simple-answer fallback is rendered.
- [ ] Switching login state in a second tab does **not** update an already-open first tab until that tab is manually refreshed.
- [ ] The logged-in top-right Logout button clears the localStorage auth key and reloads; the reloaded page hides answers.
- [ ] Authenticated and unauthenticated views work on iPad Safari and desktop.
- [ ] Inline and block mathematical expressions render properly in questions and both answer modes.
- [ ] The generated page HTML contains the editable owner-intent `<!-- ... -->` comment.
- [ ] Static build succeeds and the site works after deployment without any backend.

**Priority:** implement the straightforward user-requested behavior faithfully. Do not add security infrastructure or elaborate application features that the owner intentionally excluded.
