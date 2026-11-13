# Phase 1 — Baseline and Hugo integration

Status: integration foundation implemented. Phase 2 supplies the full preview; phase 3 supplies timed-question rendering and results. The current bank still needs phase 4 recordings before Start Quiz enables.

## Existing behavior to preserve

| Concern | Actual source | Requirement |
| --- | --- | --- |
| Build | `hugo.toml`, Hugo v0.161.1 | Keep `hugo` and ordinary `public/` static deployment |
| Home | `layouts/_default/home.html` | Preserve exercise groups, ordering, and counts |
| Math | `content/exercises/`, `layouts/exercises/`, exercise partials | Preserve content and existing URLs |
| Login | `content/login.md`, `layouts/login/single.html`, `assets/js/auth.js` | Preserve credentials, redirects, persistence, logout |
| Auth state | `math-practice.teacher-auth`, value `true` | Read for spelling teacher visibility; do not write or alter it |
| Answers | `[data-teacher-only]`, `layouts/partials/answer-section.html` | Keep hidden until teacher login; preserve rendering |
| Tabs | `assets/js/answer-tabs.js` | Preserve simple/detailed tabs and keyboard controls |
| Math rendering | Goldmark passthrough and KaTeX 0.16.22 from jsDelivr | Preserve scripts and supported delimiters |
| Design | `assets/css/main.css` | Reuse variables and 44px minimum button targets |
| Exclusions | Hugo `build.render/list: never`, with cascade | Keep excluded groups and questions excluded |

## Steps

- [x] Build a baseline into a temporary destination outside `public/`; record warnings and route inventory. Capture home, a group, a question, and login in the browser.
- [x] Record logged-out/logged-in answer visibility, invalid login, successful redirect, persistence, logout, answer tabs, and math rendering.
- [x] Verify actual template lookup on installed Hugo before choosing new filenames. Existing `_default` and type-specific paths should not be copied without testing.
- [x] Add `content/spelling/_index.md` for the parts listing and `content/spelling/part-01/_index.md` for the first part's preview, quiz, and results. No separate `/spelling/quiz/` route is needed for this revised flow.
- [x] Add dedicated spelling landing and part layout foundations using confirmed conventions, with disabled Start Quiz above the word-bank placeholder.
- [x] Populate the complete shuffled word preview from phase 2 JSON.
- [x] Transition to questions/results in place after phase 3 provides session logic.
- [x] Explain the verbal practice workflow on the part page: listen to the word/clues, spell aloud, and choose Next Question when ready. State that times are for personal reflection and the activity is ungraded; do not request typed or recorded answers.
- [x] Add a small read-only role adapter in spelling JavaScript: the existing teacher key with value `true` enables teacher visibility; storage access failure defaults to student. Preserve the existing login URL and redirect. Teachers can log in, then navigate to Spelling.
- [x] Give the part its own spelling root and role state, separate from math selectors, with storage-change/pageshow synchronization. Existing logout still reloads the current page.
- [x] Apply that role state to dynamic word/transcript rendering and recheck it on each question without resetting the timer (phase 3).
- [x] Add `assets/css/spelling.css` and `assets/js/spelling.js`. Use narrowly scoped base-template blocks or conditions to load feature assets only where needed.
- [x] Add Math and Spelling links to the shared header with Hugo-generated URLs; retain the brand destination and logout button.
- [x] Keep parts navigation and instructions usable without JavaScript; provide a JavaScript-required explanation for randomized preview and timed quizzes. Active-question preview removal is covered by phase 3.
- [x] Verify root and subpath builds before expanding interaction.

## Recommended edit boundaries

Touch `layouts/_default/baseof.html` only for navigation and spelling asset integration. Prefer dedicated CSS over shared math-style edits. Preserve existing authentication, KaTeX, exercise templates, content, and answer logic. Do not hand-edit generated `public/` files.

## Exit criteria

Both spelling routes render in the existing design. Math and login match the baseline apart from the intended navigation additions. New links and assets work under a configured base URL subpath.

## Verification record

- Baseline and normal/production subpath builds passed on Hugo v0.161.1 without warnings. `layouts/spelling/list.html` handles the landing section; explicit `layout: part` resolves `layouts/spelling/part.html` on the part section.
- All 24 existing generated HTML main sections matched the baseline exactly. Auth/tab JavaScript assets remained byte-identical; excluded math pages remained absent.
- Generated spelling page links and assets passed `/practice/` base URL checks. The shared brand now uses the home permalink, retaining `/` at the root while respecting subpaths.
- Headless Chrome local-file fixtures verified math answer visibility, KaTeX rendering, tab click/keyboard behavior, invalid login, password toggle, and logged-in login form behavior against baseline/current builds.
- Browser fixtures verified spelling student/teacher mode, storage-change updates, blocked-storage fallback, and no horizontal overflow in the narrow-window check. Full physical-device checks remain in phase 5.
- A Node VM harness using unchanged `auth.js` verified successful login, root/subpath redirects, persistent teacher visibility, and logout. Real HTTP redirect interaction was not tested because this session blocked the temporary HTTP server's socket binding.
- Temporary baseline/current output, browser fixtures/screenshots, and harnesses are under `/tmp/qna-spelling-*`, `/tmp/qna-phase1-verify.py`, and `/tmp/qna-auth-regression.cjs`; they are not project dependencies or committed artifacts.
