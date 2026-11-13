# Phase 5 — Verification and delivery

Execution scope for this step: retain the existing implementation, add repeatable authentication regression tests, published-output checks, and optional offline headless-Chrome DOM checks; document exact commands, evidence, changed-file inventory, and remaining release gates in `docs/spelling-release.md`. Browser fixtures must stay temporary, clearly distinguish mocked audio from actual word recordings, and never modify production content. No dependency or model download is implicit in verification.

Do not mark real speech review, physical iOS/Android tests, screen-reader evaluation, or deployment complete without direct evidence. Current audio prerequisites remain outstanding; a successful no-audio build is not a usable recorded Part 01 release.

Status: repeatable release checks and delivery documentation implemented. This step adds `tests/auth_regression_test.cjs`, `tests/site_release_test.py`, `tests/support/release_browser_checks.js`, and `docs/spelling-release.md`. Production application code remains unchanged. Current result: 81 passing tests, 7 skipped (5 browser checks blocked by Chrome socket permissions, 2 voice YAML checks awaiting PyYAML). Root/subpath production builds pass; actual speech, physical-device/screen-reader testing, and deployment remain open.

Final output comparison: 37 files in each root/subpath build match phase 4 byte-for-byte; 24 original HTML main sections and original auth/tab JavaScript assets match the pre-spelling baseline. Publishable MP3s/manifest remain trackable. No production audio or manifest was created.

Published-link checks identified two pre-existing root-relative login links under subpath hosting. Preserve the requested login behavior; the narrow exception and root-hosting recommendation are documented in the release checklist. Successful-login redirect destinations still pass root/subpath VM tests. Do not treat those VM tests as HTTP-browser navigation evidence.

Phase 2 supplies Python standard-library Hugo fixture tests in `tests/spelling_data_test.py` and Node preview tests in `tests/spelling_preview_test.cjs`. Phase 3 adds `tests/spelling_quiz_test.cjs` and a shared deterministic harness under `tests/support/`. Add voice-tool tests under `scripts/voice/`, and complete physical-device and screen reader checks using available tooling; avoid introducing an application framework just for tests.

Phase 4 now supplies `scripts/voice/tests/test_voice.py`: 30 tests, 28 passing and 2 skipped pending PyYAML installation. Mocked synthesis and bootstrap tests plus a real FFmpeg encode/probe from synthetic PCM pass; actual Piper speech, listening review, and full source parsing through PyYAML remain outstanding. Setup failed due to package-server DNS. Do not treat encoder fixtures as reviewed vocabulary audio or mark the synthesis acceptance gate complete.

Phase 4 regression run: all existing 45 tests pass, and root/subpath/production Hugo builds pass without warnings. Published root/subpath files match phase 3 byte-for-byte (old build directories retain some unused fingerprinted JS assets). Git checks confirm final MP3s and the manifest remain trackable. This is not a replacement for the outstanding device, listening, or real-synthesis checks below.

## Verification matrix

| Area | Required cases | Evidence |
| --- | --- | --- |
| Math | Existing routes, group/question counts, hidden content, math rendering | Baseline route and browser comparison |
| Login | Invalid/valid login, persisted state, logout, redirect, password toggle | Existing credentials/key/behavior retained |
| Answers | Visibility and simple/detailed keyboard tabs | Browser regression checks |
| JSON | Field types, duplicate word/clue IDs, quotes, UTF-8, plural clues, part membership | Valid per-part output or useful build failure |
| Manifest | Missing manifest/file, failed/stale clip, single-ID updates | Builds succeed; availability is truthful |
| Preview | Start Quiz above all part words, randomized preview, unavailable recordings | Complete word bank for both roles; shortage explained |
| Selection | Independent preview/session shuffle, 10 distinct IDs, part isolation, short/empty bank | Correct queue/count; no cross-part selection |
| Roles | Student, teacher, storage errors, cross-tab changes, logout | Words/transcripts only for teachers during questions |
| Flow | Start, Next Question, rapid repeated events, final Finish Quiz, new quiz | Each transition recorded once without reload |
| Verbal practice | Instructions, no answer form, no microphone/recognition requests, neutral summary | Student spells aloud and self-assesses time without automated grading |
| Timing | Known clock advances, replay, audio failure, background, device sleep, role changes | No interval drift/reset; exact stored durations |
| Results | Word order, last question duration, frozen rows, total as final item | Per-word times reconcile with total; both roles see results |
| Answer exposure | Preview removal, transcripts, title, labels, hidden DOM | No student word/transcript in active question DOM |
| Audio | Replay, broken URL, rejected play, rapid switching, navigation | No overlap or stale status |
| Accessibility | Keyboard, focus, announcements, 320px width, enlarged text | Operable and understandable controls |
| Mobile | iOS/iPadOS Safari and Android Chrome where available | Gesture-driven playback and usable navigation controls |
| Voice validation | Nested content, malformed YAML, unsafe paths, duplicate IDs | Errors without unsafe writes |
| Fingerprints | Changed text/model/settings/encoder; deleted outputs | Correct per-clip invalidation |
| Commands | Dry-run, list, ID selection, plural clip selection, force, missing tools/model, foreign cwd | Correct writes, messages, exit codes |
| Resilience | Partial failure, atomic writes, concurrent runs, manual overrides | No false success or overwritten overrides |
| Synthesis | One real sample, probe, listening, unchanged second run | Valid mono MP3 and incremental skip |

## Steps

- [x] Run focused parsing-envelope, fingerprint, selection, bootstrap, and CLI tests with mocked synthesis/metadata. Assert that dry-run neither writes files nor invokes synthesis. Real YAML integration is a separate outstanding check.
- [x] Run temporary Hugo fixture builds for malformed and valid data, missing manifests, stale audio, and nested content. Keep invalid fixtures out of production content.
- [x] Build regular/production output to temporary destinations; inspect spelling routes/JSON, compare existing math output to the baseline, and test future-part isolation with fixtures.
- [x] Build with `--baseURL https://example.org/practice/`; verify spelling navigation, assets, JSON and fixture audio prefixes. Existing login-link exception is documented separately, not fixed here.
- [x] Exercise the full preview → 10 timed questions → results → new quiz flow for both roles, short/empty datasets, and unavailable audio through deterministic tests. Confirm no answer-entry or correctness UI. Fresh browser assertions remain unchecked below.
- [x] Verify instructions and implementation invite spelling aloud without microphone/recognition, answer submission, correctness, rankings or speed grades; results are neutral self-assessment times.
- [x] Run injected-clock timing tests for activation, listening/background time, exact-once advancement, frozen results, repeated events, nonnegative durations, reconciliation/rounding, refresh and history restoration.
- [x] Test all 10 result words in order with per-question durations, including the last, plus a reconciled final Total time item.
- [ ] Verify existing teacher-login and answer tabs through browser interaction. Spelling may read the math auth key but must never write it or alter credentials, login redirect, or math selectors/logic. Storage failure must render student mode.
- [ ] Verify a logged-out active question has no word/transcript text in its DOM or accessible labels. The preview is intentionally visible before Start, and results reveal all selected words after Finish. Recheck visibility after role changes and question transitions.
- [ ] Generate one word's pronunciation and all its clue types; inspect codec, channel count, sample rate, and duration with ffprobe. Listen, rerun unchanged, then alter one clue to verify selective regeneration. Test multiple clues and reordered stable IDs.
- [ ] Review all starter pronunciations before first deployment. Report specific unverified devices or synthesis prerequisites if unavailable.
- [x] Run production builds and focused suites; test unintended word-page suppression, role-sensitive answer removal and stale manifest availability. The no-audio build passes, not the recorded-practice release gate.

Fresh browser/device tasks remain unchecked because this session denies Chrome socket operations before page execution. Optional repeatable fixtures now cover the requested DOM flow, 320px enlarged-text frame, login error/toggle and math keyboard tabs when run in an allowed environment; fetching/audio are mocked. Existing deterministic tests pass but are not a substitute for those browser/device checks.

## Delivery steps

- [x] Update the root README with routes, verbal quiz flow, roles, linked authoring/release documentation, commands and static deployment; retain existing math documentation.
- [x] Document ungraded confidence practice, elapsed listening/background-inclusive time, no pause/countdown/score/resume, and unchanged teacher-login-then-Spelling navigation.
- [x] Document pinned vs actually verified versions, source/license references, setup, switching, review, overrides and troubleshooting under `scripts/voice/README.md`; clearly report installed Piper verification still outstanding.
- [x] Document edit → dry-run → samples/listen → batch/review → manifest checks → tests → Hugo → existing hosting release order.
- [x] Explain developer-only Piper and static deployed output, with no synthesis/download during Hugo builds.
- [ ] Include reviewed MP3s and JSON in deployment output; exclude models, environments, and temporary audio.
- [x] Inventory feature files and this step's additions, verified test/build commands, evidence and outstanding prerequisites in `docs/spelling-release.md`. No hosting destination is configured or deployment claimed.

## Acceptance gate

Existing math/login behavior passes regression checks. A part page displays Start Quiz above its complete randomized word bank, selects 10 distinct timed questions for spelling aloud, applies the specified teacher/student text visibility, and finishes with ordered words/durations plus total time at the bottom. Students use time for self-assessment; no answer is collected or graded. Markdown is the vocabulary source of truth; recordings are static; offline tooling supports selective regeneration with truthful manifest status. A no-audio build may succeed, but a usable Part 01 release needs reviewed recordings for its advertised playable words and published clues.
