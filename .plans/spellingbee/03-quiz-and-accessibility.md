# Phase 3 — Quiz, playback, and accessibility

Status: implemented. Automated tests and headless Chrome exercise timed questions, visibility, playback, results, and restart. The current published bank has no pronunciation recordings yet, so Start Quiz stays disabled until phase 4 supplies them. Physical mobile-device and screen reader verification remains in phase 5.

Use explicit states: loading → preview → asking → results, plus a recoverable load-error state. Keep the selected queue, index, per-question elapsed milliseconds, timing anchors, and playback state in memory. Read the existing teacher-login state solely for word/transcript visibility; preserve math authentication behavior.

This is ungraded verbal confidence practice. Students listen, spell aloud, and advance themselves; the application records elapsed time without evaluating an answer. No text-entry form, microphone, recording, transcription, speech recognition, or automatic spoken-answer comparison is needed.

## Session steps

- [x] Reuse the phase 2 per-part JSON loader, preview shuffle, and load-error retry; add the session-specific state for no playable pronunciations rather than fetching a second word list.
- [x] Show concise instructions: "Listen to the word and clues, spell the word aloud, then choose Next Question when you are ready. Your times help you reflect on your practice; this activity is not graded."
- [x] Render Start Quiz above the full part word list in randomized order for both roles. Display total/playable counts and explain any shortfall below 10 before starting.
- [x] On Start Quiz, independently Fisher–Yates shuffle playable records and select 10 distinct IDs, or the available count if fewer. Never mutate the preview/source collection or select another part's records.
- [x] Remove the preview from the DOM while the quiz is active. Render question 1 and start its timer; do not autoplay any recording.
- [x] Show question number, semantic progress, an elapsed timer, Play Word, available clue recordings, and Next Question. On the final question replace Next Question with Finish Quiz.
- [x] For students, render no word or clue transcript during active questions. Keep target words/transcripts out of titles, tooltips, ARIA labels, hidden elements, and DOM IDs. Do not merely conceal teacher text with CSS.
- [x] For teachers, show the active word and complete available transcripts for all clues, alongside matching audio controls. Use the unchanged existing teacher-login value; storage errors default to student. Role changes must not reset timing or selection.
- [x] Present groups for Definition(s), Example Sentence(s), Part of Speech(s), and Origin(s). Each clue has a numbered or neutral play label; teacher transcripts identify the matching text. Explain missing origin content or unavailable audio with neutral text.
- [x] Use `textContent` for vocabulary and transcripts. No typed answer, Submit, correctness feedback, reveal/skip, scoring, or retry-missed controls are part of this revised flow.
- [x] Next Question records elapsed milliseconds exactly once, stops playback, advances, renders the next question, and starts its timer. Use a transition guard against rapid clicks/repeated key events; do not apply one click twice to adjacent questions.
- [x] Finish Quiz records the last question once, stops playback/timer updates, and renders results for both roles. List each selected word numbered in session order with its recorded duration; put Total time after the last word.
- [x] Describe the results as a practice summary. Show durations without correct/incorrect marks, scores, pass/fail, rankings, or speed-based grades. Let students reflect on their confidence and time themselves; no self-grading form is required.
- [x] Offer Start New Quiz after results, returning to a freshly shuffled preview without reload. A subsequent start independently samples a fresh queue; words may recur between quizzes.

## Timing rules and recommendations

- [x] Treat timing as elapsed duration, with no deadline, automatic advance, or pause button. Start when a question becomes active, not on first playback.
- [x] Use timestamp differences rather than counting interval ticks. A UI interval only refreshes the display; throttling must not lose elapsed time. Choose a monotonic elapsed clock and test background/device-sleep behavior; if sleep needs a wall-clock reconciliation, document it and guard against negative durations or system-clock changes.
- [x] Count playback, replay, reading, thinking, and time spent in another tab as part of the active question. Do not reset time on clue playback, audio failure, or role changes.
- [x] Treat durations as the time spent on each question, not a measurement of correctness or speaking speed alone. Replays and different random words can affect time; do not infer improvement automatically from a shorter total.
- [x] Use a single transition boundary timestamp to end one question and begin the next, avoiding unexplained gaps or double counting. Retain unrounded durations and compute total as their sum.
- [x] Recommend displaying `mm:ss.s`; round cumulative boundaries consistently so displayed question durations add up to the displayed total. Show zero/very short durations safely. Freeze final values after completion.
- [x] Keep timer updates out of live regions to avoid continuous screen reader announcements. Announce question changes and completion instead.
- [x] Refresh/leaving abandons the in-memory quiz; no persistence is planned. State this in instructions, and test that browser history restoration cannot silently resume a stale timer.

## Audio steps

- [x] Use one playback controller with on-demand MP3 loading, no page-load autoplay, and no download of all clips at startup.
- [x] Stop/reset the previous recording before playing another. Show loading, playing, unavailable, and failure states; catch rejected playback promises and media errors.
- [x] Prevent stale events or promises from updating a newer playback request.
- [x] Stop playback on Next Question, Finish Quiz, restart, and page exit; allow repeat playback without overlap.
- [x] Offer replay on recoverable errors while leaving Next Question/Finish Quiz usable. Audio failure never reveals student transcripts or resets elapsed time; teacher transcripts remain available.

## Accessibility steps

- [x] Scope styles beneath a spelling root and reuse site design tokens. Maintain 44px minimum targets, visible focus, 320px layouts, and enlarged-text usability.
- [x] Use native buttons with normal Enter/Space activation. Avoid global shortcuts that accidentally advance questions.
- [x] Announce question changes and audio status through appropriate live regions. Move focus to the new question heading and results heading at transitions, avoiding automatic activation of the next button.
- [x] Use neutral accessible labels and never start audio as a side effect of focus changes.
- [x] Verify focus movement, native button keyboard handling, semantic progress, live status regions, and a 320px layout with automated/browser fixtures.
- [ ] Complete physical iOS/iPadOS/Android touch and user-gesture audio checks, screen reader listening, and device sleep testing in phase 5.

## Recommendations and exit criteria

Omit browser speech fallback in the first release; consistent prerecorded audio is easier to review. Students may hear complete clues but see no written transcripts during questions. The full word bank is intentionally visible before starting, and final words are visible after finishing. Describe this as ungraded verbal spelling bee practice that builds confidence, with timing for personal reflection.

A participant starts from a shuffled part preview, spells aloud during 10 distinct timed questions, and sees each word/time plus a total at the bottom. No response is collected or graded. Teacher word/transcript visibility follows existing login state; active student questions expose neither. Timing records once per transition, playback never overlaps, and another quiz can start without reload.

## Verification record

- Twenty Python/Hugo data tests, seven preview tests, and eighteen quiz tests pass. The quiz harness uses a controlled clock, DOM, and audio promises to cover exact durations, cumulative rounding, repeated events, stale controls across sessions, audio races, missing/rejected playback, role changes, restart, and history restoration.
- Headless Chrome fixtures use the actual 249-word JSON, with twelve temporarily playable words and a native MP3 test tone. Student/teacher questions, role changes, replacement/stop playback, ten unique result words, reconciled totals, restart/history events, and the 320px frame pass. The test tone is under `/tmp` and is not a synthesized word or a published asset. Browser autoplay restrictions are overridden only for this automated native-playback check.
- Root and production subpath Hugo builds pass. Existing math/login HTML and original authentication assets remain unchanged. No microphone, response form, correctness calculation, or grade is introduced.
- Timing uses monotonic time while visible and wall-time reconciliation while hidden. Hidden-period system-clock changes cannot be distinguished perfectly from device suspension; this limitation and pending physical-device checks are documented in `docs/spelling-content.md`.
