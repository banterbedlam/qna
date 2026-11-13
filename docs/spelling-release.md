# Spelling Bee verification and release

## Current status

The ungraded verbal quiz, 249-record Part 01 bank, Hugo integration, and offline voice tooling are implemented. The user has installed Cori and generated all original 996 recordings; their fingerprints and checksums validate. All 249 pronunciations are playable. Editorial review now covers the full bank, preserving the original pilot and primary clues. The enrichment plans 341 new recordings (including the earlier 23 pending pilot clips), while origin explanations deliberately have no TTS. Complete incremental generation/listening and the remaining device/accessibility gates before release.

Phase 5 adds repeatable authentication, published-output, and browser-fixture checks without changing production math, login, spelling JavaScript, templates, or content. Test success with skipped prerequisites is not release approval.

Full-bank editorial follow-up: 92 tests pass and 5 browser methods skip due to sandbox socket restrictions. Data/source checks now cover all 249 enriched records, while voice discovery verifies 1337 planned clips and 22 shared languages. The real dry-run reuses all 996 original recordings and identifies 341 pending enrichment clips without generating or changing audio. Root/subpath production builds pass; listening review remains required.

## Repeatable checks

From the repository root, with Python 3.10+, Node.js, and Hugo available:

```sh
python3 -m unittest discover -s tests -p '*_test.py' -v
node tests/auth_regression_test.cjs
node tests/spelling_preview_test.cjs
node tests/spelling_quiz_test.cjs
python3 -m unittest discover -s scripts/voice/tests -v
bash -n scripts/voice/setup.sh
node --check tests/support/release_browser_checks.js
hugo --environment production --destination /tmp/qna-spelling-release-root
hugo --environment production --baseURL https://example.org/practice/ --destination /tmp/qna-spelling-release-subpath
```

Tests build fixtures under temporary directories and clean them up. No server, npm dependency installation, or production word/audio edits are needed. Models and speech are not downloaded by the test commands.

`tests/site_release_test.py` checks production root/subpath links, asset SHA-256 integrity, JSON scope, opaque recording paths, word-page suppression, ungraded instructions, math/login structure, hidden math content, and spelling-only asset inclusion. It preserves a narrow exception for the pre-existing login links described below; all spelling links must respect the configured prefix.

When Chrome/Chromium is available and allowed to run, the same suite prepares temporary pages from actual built HTML/CSS/JavaScript and exported word JSON. It exercises student/teacher questions, role changes, ten-question results, neutral timing totals, restart, question/result focus, 44px control heights, invalid login, and math keyboard tabs. The enlarged-text case uses a real 320px iframe viewport and enlarged type. JSON fetching and audio objects are mocked; only the first twelve fixture words are marked playable. External KaTeX CDN resources are removed from these offline fixtures. These checks do **not** prove native MP3 playback, network serving, successful HTTP login redirects, actual KaTeX rendering, screen-reader behavior, or physical-device compatibility.

Browser checks explicitly skip when Chrome is absent or the environment denies its socket operations; other browser errors fail. Do not count skipped browser checks as passed. The Node auth tests separately verify the unchanged credentials, storage key, successful root/subpath redirect destinations, persisted visibility, logout/reload, invalid login, password toggles, and math-renderer integration using a VM, not actual HTTP navigation.

## Verification evidence

Historical phase 5 run on 2026-10-21 (before the user's subsequent audio setup/generation and the ten-word enrichment):

| Check | Result / limitation |
| --- | --- |
| Existing data/source tests | 20 pass, including malformed/valid Hugo fixtures and manifest failure/staleness |
| Published-site checks | 3 pass for root and `/practice/` production output |
| Preview and timed quiz | 25 Node tests pass with controlled DOM/clock/audio |
| Authentication regression | 5 Node tests pass using unchanged `auth.js` |
| Voice tools | 28 pass; 2 real-PyYAML integration tests skip because the package is missing |
| Headless browser rerun | 5 test methods skip: Chrome exits at a denied socket operation before page execution |
| Shell/JavaScript syntax | Setup shell and browser-check script pass syntax checks |
| Real speech / review | Not performed: earlier package installation failed resolving the package server; Piper/model/PyYAML remain absent |
| Physical devices / assistive technology | Not available; manual checks below remain required |

Total: **81 passing tests, 7 explicitly skipped** across the listed suites. Prior phases recorded transient headless checks, including native MP3 test-tone playback; those are historical evidence, not a successful rerun of this phase's new browser suite or reviewed word speech.

Production root/subpath builds must pass without warnings. Regression comparison against the saved pre-spelling baseline checks the math/login main content; comparison against phase 4 checks that this verification-only step does not change published output. Temporary build directories are not committed regression fixtures, and cannot replace the repeatable tests above on another machine.

This run confirmed all 37 published files in each root/subpath build are byte-identical to phase 4. All 24 original HTML main sections and original auth/tab JavaScript assets match the pre-spelling baseline. Git ignore checks still leave publishable MP3s and the manifest trackable while excluding models/environments.

### Existing limitation left unchanged

The login page has two existing “Back to exercises” links that resolve to `/exercises/` rather than `/practice/exercises/` under a subpath. They were already present before spelling integration. The successful-login JavaScript redirect uses the brand's base URL and is covered separately. This phase deliberately preserves the requested unchanged login behavior rather than silently fixing unrelated navigation. For initial hosting, a root deployment avoids these links' subpath limitation; fix them separately if subpath deployment is required.

## Manual acceptance checklist

Run these checks against an actual HTTP-served build with reviewed recordings, not the offline mocked fixtures:

- [ ] Install voice dependencies/models and run the full virtualenv suite without the two PyYAML skips. Follow the [voice setup and review instructions](../scripts/voice/README.md); all voice-production details live there.
- [ ] Review one real word and all its clue recordings, test an unchanged incremental run and an edited clue, then generate and listen to all advertised Part 01 recordings. Verify pronunciation, transcripts, MP3 format, and permissions/credit.
- [ ] Run the generator's `--check --all` successfully immediately before the final Hugo build. Commit reviewed publishable MP3s and `data/spelling_audio.json`; keep models, environments, caches, and temporary WAVs untracked.
- [ ] At `/spelling/part-01/`, confirm Start Quiz appears above all 249 randomized words. Start it and complete ten distinct verbal questions without a page reload; the active preview must disappear.
- [ ] In student mode, check the rendered DOM and accessible labels: no target word or clue transcript appears while a question is active. In teacher mode, words and transcripts appear. Log in at `/login/`, accept its unchanged redirect to Math, then navigate to Spelling. Verify logout and cross-tab role changes.
- [ ] Replay word/clue recordings, replace/stop playback, advance while playing, test a broken clip URL, and retry. On iOS/iPadOS Safari and Android Chrome, confirm playback starts from a real tap and never overlaps. A mocked `play()` promise is not sufficient evidence.
- [ ] Leave a question open while listening, thinking, switching tabs, and putting the device to sleep. Next/Finish should record each question once. Check the ordered ten result words, individual times including the last, and total at the bottom; displayed times must add up. Start New Quiz returns to the preview; refresh/history restoration must not resume an abandoned timer.
- [ ] Use keyboard Tab/Shift+Tab, Enter/Space, and math answer-tab arrow/Home/End keys. Inspect visible focus, announcements, question/result focus movement, 320px layout, and 200% enlarged text. Test VoiceOver or another screen reader; a live ticking timer must not drown out instructions.
- [ ] Check the existing home, exercise group/question, login, hidden exercises, simple/detailed answers, and actual KaTeX rendering over HTTP. Test invalid/valid login, password toggle, persisted teacher visibility, logout, and redirect. For subpath hosting, resolve or explicitly accept the known existing login-link limitation.
- [ ] Confirm there is no answer input, microphone permission, speech recognition, correctness score, pass/fail, ranking, or speed grade. The purpose is confident spelling aloud; elapsed time supports self-reflection, not a competition or accuracy assessment.

Timing includes listening, replays, and background time, with no pause or countdown. Sessions are in memory only. Hidden-period system-clock changes can affect device-suspension reconciliation; do not present the timer as a precision benchmark. All static data remains browser-inspectable: teacher text visibility is presentation, not secure examination access control.

## Deployment gate

Release order: edit vocabulary → dry-run → generate samples → listen/correct → generate remaining clips → review → validate the complete manifest → run tests/device checks → build Hugo → upload `public/` through the existing hosting process. Ordinary Hugo builds do not synthesize or download anything. The deployed application needs static HTML/CSS/JS/JSON/MP3 only; Node/Python/Piper are development tools.

Use `hugo` for root hosting, or configure the final `--baseURL` before building for a subpath. Inspect `/spelling/`, `/spelling/part-01/`, and `/spelling/part-01/words.json` on the actual host. Confirm MP3 and JSON responses work, then complete the manual checklist. No hosting destination was supplied and nothing has been deployed. Do not announce playable Part 01 until reviewed recordings and the remaining acceptance gates are satisfied.

## Feature file inventory

This is an inventory of spelling implementation files, not a claim that previously untracked project files can be classified by Git history. Phase 5 itself adds the three release/auth test files and this document, and updates the README/content docs/plans; production sources remain unchanged.

| Files | Purpose |
| --- | --- |
| `hugo.toml`, `layouts/_default/baseof.html` | Per-part JSON format, navigation, scoped asset inclusion |
| `content/spelling/_index.md`, `content/spelling/part-01/_index.md` | Landing, part metadata and verbal-practice instructions |
| `content/spelling/part-01/words/*.md` (249 files) | Immutable IDs and authored word/clue metadata |
| `layouts/spelling/list.html`, `part.html`, `part.spellingwords.json` | Landing, part UI and JSON rendering |
| `layouts/partials/spelling/vocabulary.html`, `audio.html` | Content validation and truthful recording availability |
| `assets/css/spelling.css`, `assets/js/spelling.js` | Scoped layout, preview, roles, timing, playback and results |
| `scripts/voice/` | Offline setup, configuration, dependency pins, generator, tests and instructions; see its README's file map |
| `tests/spelling_data_test.py` | Hugo/content/manifest fixtures and original-bank comparison |
| `tests/spelling_preview_test.cjs`, `spelling_quiz_test.cjs`, `support/spelling_harness.cjs` | Deterministic preview/session/timing/playback tests |
| `tests/auth_regression_test.cjs` | Existing authentication and redirect regression tests |
| `tests/site_release_test.py`, `support/release_browser_checks.js` | Published-output and optional headless browser checks |
| `.gitignore`, `README.md`, `docs/spelling-content.md`, `docs/spelling-release.md` | Tracking rules, usage, content contract and release gates |
| `.plans/spellingbee/*.md`, `examples-01.txt` | Implementation decisions, evidence and retained original list |
| `static/audio/spelling/`, `data/spelling_audio.json` | Reserved publishable recordings/manifest; not populated yet |

Existing math content, `assets/css/main.css`, `assets/js/auth.js`, `assets/js/answer-tabs.js`, login templates, and teacher credentials remain unchanged by this feature's application logic.
