# Spelling Bee implementation plan

Latest follow-up: [complete remaining-word review](08-complete-word-review.md). All 239 remaining records are now enriched, keeping the first ten and all primary clues unchanged. The whole bank has two examples and sourced origin explanations, plus selected extra senses; the shared catalog has 22 labels. The current dry-run reuses 996 recordings and plans 341 enrichment clips in total. No new synthesis was run during editorial review.

Current follow-up: [phase 6 enrichment/shared origins](06-enrichment-and-shared-origins.md). The user completed the original Cori bank (996 successful, current clips). They approved a ten-word editorial review and the label Language(s) of origin. Shared labels and text-only explanations preserve existing recordings; new examples/senses/origin labels need only incremental generation.

Latest voice update: default changed to user-selected British female `en_GB-cori-high`. The user's setup installed Piper/PyYAML and the former US model; all 30 voice tests now pass in the virtualenv, including the two previously skipped YAML checks. Installed Piper API checks pass, but this agent's Cori download attempt failed resolving the server. Run `scripts/voice/.venv/bin/python scripts/voice/bootstrap.py` from a network-enabled terminal, then generate/listen to a sample. Older phase/test counts below record their original runs.

Status: phases 1–3 implemented: 249 Part 01 Markdown records, validated per-part JSON, a randomized preview, timed verbal questions, teacher/student text visibility, audio playback, and results. Phase 4 offline voice tooling is implemented with 28 passing tests and 2 skipped real-YAML checks; package-server DNS blocks dependency/model installation and actual speech verification. Start Quiz enables for recorded words automatically; it remains disabled until reviewed pronunciation recordings exist. Follow [voice setup and review](../../scripts/voice/README.md) before the phase 5 release gate.

Plan location: `.plans/spellingbee/`, renamed by the user and verified writable.

Phase 5 verification/delivery automation and documentation are now implemented: 81 tests pass and 7 explicitly skip (5 browser checks denied socket permissions, 2 real-YAML checks missing PyYAML). Root/subpath production output checks pass. See [release evidence and remaining gates](../../docs/spelling-release.md). The recorded Part 01 release is not complete: reviewed audio, installed Piper validation, fresh browser/device/screen-reader acceptance, and actual deployment remain outstanding. Two pre-existing login subpath links are documented without changing the requested login behavior.

Source: [Spelling Bee brief](../../.agents/CODEX_HUGO_SPELLING_BEE.md), revised by the user's part-based timed quiz requirements. The latest requested flow takes precedence over the original typed-answer practice flow.

## Agreed quiz flow

The purpose is to build students' confidence in answering spelling bee questions verbally. This is ungraded practice: students spell aloud, advance when ready, and use the recorded times for their own reflection. The site does not judge their spelling or turn time into a grade. Keep the requested Start Quiz / Next Question / Finish Quiz labels while explaining this purpose in the instructions.

1. `/spelling/` lists available parts; `/spelling/part-01/` is the first quiz page.
2. The part page displays **Start Quiz**, followed by every word in that part in randomized order. This preview is visible to both students and teachers.
3. Start Quiz independently selects 10 distinct random words from that part, hides the preview, activates question 1, and starts its elapsed timer.
4. During each question, students cannot see the word or any clue transcript. Teachers see the word and transcripts for definitions, example sentences, parts of speech, and origins. Both can play available recordings.
5. **Next Question** records the current question's elapsed time and activates the next word. Question 10 shows **Finish Quiz** instead.
6. Finish Quiz records the final duration and displays the 10 words in question order, their individual times, and the total time as the last summary item. Results are visible to both roles.

This flow has no typed-answer input, answer checking, correctness scores, reveal/skip actions, or retry-missed mode. It also requires no microphone access, voice recording, speech recognition, or automatic evaluation of spoken answers. A new quiz can be started from the completed screen.

## Reading and execution order

1. [Baseline and Hugo integration](01-baseline-and-integration.md).
2. [Vocabulary, JSON, and audio contract](02-vocabulary-and-json.md).
3. [Quiz, playback, and accessibility](03-quiz-and-accessibility.md).
4. [Offline Piper tooling](04-offline-voice-tooling.md).
5. [Verification and delivery](05-verification-and-delivery.md).

The phase 2 contract is shared by the implemented quiz and voice generator. Checkboxes within each phase distinguish completed implementation from outstanding integration/release work.

## Recommendations

- Preserve the current home page and `/exercises/` routes; add Math and Spelling navigation without introducing a new `/math/` hierarchy or changing branding.
- Use vanilla JavaScript, in-memory sessions, dedicated spelling layouts, and scoped CSS. Read the existing teacher-login state without changing credentials, math behavior, login redirects, or answer tabs.
- Use opaque immutable IDs such as `sb-0001`, one Markdown file per word within its part, and a Hugo-generated JSON index per part, e.g. `/spelling/part-01/words.json`.
- Use the reviewed contents of [examples-01.txt](examples-01.txt) for Part 01. Remove duplicates and resolve ambiguous entries before conversion; retain the original source file.
- Keep quiz length fixed at 10 with no difficulty/length controls in the first version. Optional editorial difficulty metadata can remain for future use.
- Remove the preview and all student word/transcript DOM content while a question is active. Teachers receive complete transcripts without answer masking. Public data remains browser-inspectable.
- Require current prerecorded word audio for playable questions. Display total and playable counts separately; missing clue audio only disables its Listen button. Explain when no words are playable.
- Keep a Play Word button for pronunciation, alongside Definition(s), Example Sentence(s), Part of Speech(s), and Origin(s) controls. For repeated fields, use an explicit play control per recording.
- Count listening, replays, thinking, and background-tab time in the current question. Use elapsed timestamps, record each question once, and derive the final total from stored durations. Show elapsed time, not a countdown.
- Present times neutrally as self-assessment information. Do not add pass/fail outcomes, speed grades, rankings, target times, or claims that faster answers are more accurate. Different random word selections can have different difficulty.
- If fewer than 10 words have playable pronunciation audio, use the available count and explain the shortened quiz before starting. Disable Start Quiz if none are playable.
- Use the user-selected British female `en_GB-cori-high` voice per generated set, mono 64 kbps MP3, and content fingerprints. This supersedes the initial US LJSpeech default. Defer optional browser speech fallback to preserve consistent pronunciation.
- Commit reviewed publishable MP3s and the Hugo-readable manifest. Ignore models, environments, WAVs, and caches so deployment requires Hugo alone.
- Defer optional reference pages, timing persistence, pause/resume, and audio cleanup commands. Refreshing or leaving abandons the in-memory session.

## Inspection findings

Hugo v0.161.1 is installed and matches the root README. The site uses custom layouts, YAML frontmatter, Hugo asset fingerprinting, and no configured theme. Existing math lives under `content/exercises/`; login is `/login/`. Initial inspection found no test suite, package manifest, or deployment workflow. Phase 2 adds focused Python/Hugo and Node preview tests under `tests/` without adding runtime dependencies.

Python 3.13.5 and FFmpeg/ffprobe 7.1.5 are present. Piper's tagged API and the selected US LJSpeech model-card/dataset references were reviewed; installed Piper compatibility, model assets, and actual synthesis remain unverified because package installation failed resolving its server. No applicable `AGENTS.md` was found in the inspected ancestor directories or repository. Git status is now available; inspected project files were untracked when phase 1 began, so regression comparisons use a baseline Hugo build rather than a committed revision.

## References checked during planning

- [Hugo output formats](https://gohugo.io/configuration/output-formats/): named formats can be enabled for individual pages; scope vocabulary output to spelling.
- [Piper Python API](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md): documents voice download, `PiperVoice.load`, and `synthesize_wav`.

Verify the installed Piper version and Hugo template lookup during implementation. Documentation inspection does not establish that dependencies, models, or real synthesis work locally.
