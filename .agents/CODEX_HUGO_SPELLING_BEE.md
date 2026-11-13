# Codex task: Add Spelling Bee to the existing Hugo learning website

## Goal

Extend **this existing Hugo repository** with an interactive English spelling bee feature. Keep the existing mathematics question-and-answer experience working **exactly as before**. Reuse the current site's design, deployment approach, and static hosting. Build a **separate spelling bee template / interaction**, similar to a lightweight quiz or personality questionnaire, not a math-article page.

**Also implement all required offline audio-generation scripts using Piper TTS under `scripts/voice/`.** Audio generation is a **developer-time batch process**, never a production request handler. The deployed site must run as static HTML/CSS/JS/JSON/audio only, with **no backend, database, runtime TTS API, or secrets**.

Implement the feature, not merely a plan. Prefer a small, maintainable implementation and sensible defaults over unnecessary dependencies.

## Step 0 — Inspect the existing repository before editing

1. Inspect the current Hugo version/config (`hugo.toml`, `hugo.yaml`, etc.), theme, layouts, content organization, static assets, CSS/JS conventions, build/deploy commands, and existing math routes.
2. Identify the actual existing math content type and the teacher-login/localStorage answer-visibility implementation. Preserve them. **Do not change credentials, authentication behavior, answer rendering, URLs, or math content** just to support spelling bee.
3. Respect any existing `AGENTS.md`, project conventions, and tests.
4. Use the repository's Hugo layout conventions rather than blindly copying example paths below; Hugo layout lookup varies with site version.
5. Avoid adding Vue, Nuxt, React, a Node server, or an API unless already present and genuinely necessary. Vanilla JS is preferred.

## Experience and routes

Integrate these destinations into the site's navigation in a manner consistent with the existing site:

- `/math/` or the **existing** math routes: unchanged.
- `/spelling/`: Spelling bee landing page, instructions, and **Start practice** button.
- `/spelling/quiz/`: Single-page interactive spelling quiz, with no full page reload between questions.
- Optional `/spelling/words/<slug>/` individual reference pages **only if useful**; they are not required for the quiz.

### Practice flow

1. Choose a quiz length (default 10; options 5, 10, 20, or all available words), and optionally filter difficulty. Keep controls simple.
2. Shuffle the eligible words, without repeating a word within a session. If fewer words are available than the chosen length, use the available number and display it accurately.
3. Show a question number, progress indicator, a prominent **Play word** button, a spelling input, and buttons for **Definition**, **Example sentence**, **Part of speech**, and **Origin** when available.
4. **Never render the target word visibly before answer submission or explicit reveal.** Hide it from the normal UI, page title, tooltips, button labels, ARIA text, network-facing filenames if avoidable, etc. The browser necessarily receives answers, so this is **not secure exam anti-cheating**. Do not promise otherwise.
5. Tapping a clue reveals its text and offers a separate **Listen** button if audio is available; the student can replay pronunciations as often as desired.
6. Typed spelling is checked **case-insensitively and after trimming surrounding whitespace**, but otherwise strictly (do not silently remove accents, punctuation, or internal spaces). Support optional explicit accepted variants in content metadata.
7. Show correct/incorrect feedback, the correct spelling after submission, the student's submitted answer, and a **Next** button. Provide a **Reveal / Skip** action that counts as not correct, with a clear confirmation if useful.
8. At the end, show total correct, incorrect/skipped, percentage, and a review of missed words with their correct spellings. **Retry missed words** and **Start over** should work without a page refresh.
9. On mobile, provide large tap targets, functional keyboard input, accessible labels, visible focus states, and an intuitive workflow. Do not automatically play audio on page load; require a user action (especially important on iOS/iPadOS).
10. Keep the existing math answer-login behavior separate. Spelling quiz feedback is visible to students without teacher login.

### Audio behavior

- **Primary audio source: generated static MP3 files**, played with `HTMLAudioElement` / native browser audio APIs, on iPadOS, iOS, and Android.
- Separate audio per word, definition, and sentence. Part-of-speech and origin audio are optional, but desirable if fields exist.
- Provide loading/playing/error state, a way to replay, and stop or replace current playback when starting another clip or advancing a question. Prevent overlapping clips.
- If an MP3 is missing, gracefully show that audio is unavailable while still displaying textual clues. An **optional** Web Speech API fallback can be offered, clearly distinguished from the standardized prerecorded audio. Do not make browser TTS mandatory.
- Use URLs compatible with Hugo's configured base URL or subpath; avoid hardcoded absolute domain or `/`-root assumptions if the repository uses a subpath.
- Do not fetch all MP3 bytes at quiz startup; load clips on demand.

## Vocabulary data format

**Keep the repository's existing “one Markdown file per item” convention.** Add one Markdown file per spelling word, e.g. `content/spelling/meticulous.md`, with a **stable, unique `id`** that is independent of display title or slug. Use YAML frontmatter (or the existing project's established format).

Sample item (illustrative; adapt to real template conventions):

```yaml
---
title: "Meticulous"
id: "meticulous-001"
word: "meticulous"
difficulty: 3
part_of_speech: "adjective"
definition: "Showing great attention to detail; very careful and precise."
sentence: "She was meticulous when checking her homework."
origin: "Latin"
accepted_answers: []
# Optional explicit pronunciation override for Piper; do not confuse it with the displayed spelling.
pronunciation_text: "meticulous"
---
```

Provide **at least 10 useful sample English words** across difficulty levels, with accurate definition, sentence, part of speech, and origin (omit origin if uncertain; do not fabricate etymologies). Keep sentences educational and age-appropriate. Every example sentence should actually contain the correct word, with grammatical inflection only when appropriate.

### Build-time dataset

Generate a JSON vocabulary index using Hugo templates/build logic from the Markdown content, preferably at a stable URL such as `/spelling/words.json` (or another documented path). The quiz fetches it once per session.

- Include stable ID, word, difficulty, definition, sentence, clues, accepted answers, and audio URLs/availability where present.
- Use Hugo JSON encoding rather than manually concatenating strings, and validate content for missing/duplicate IDs.
- Ensure development and production builds generate the JSON successfully.
- Keep content and audio metadata in one maintainable source of truth; don't manually duplicate the word list in JS.
- Do not accidentally show the correct word in the quiz's visual content before submission. A browser-inspectable JSON payload is acceptable because this is a practice app, not a secure exam.

## Piper TTS tooling — required

**All custom generation scripts, configuration, Python dependencies, helper scripts, and documentation related to voice production must live under `scripts/voice/`.** The generated *publishable audio* belongs in an appropriate Hugo public/static assets location (e.g. `static/audio/spelling/`) unless the current project suggests a better equivalent.

The scripts must run **locally on Debian/Linux** with Python 3 and FFmpeg. Use Piper for **offline synthesis after the voice model has been downloaded**. Do **not** use Microsoft Edge TTS, Google Cloud TTS, paid APIs, or a runtime service.

Suggested structure (adapt as needed):

```text
scripts/voice/
├── README.md                   # exact setup and daily commands
├── requirements.txt            # include piper-tts, YAML parser, etc. as required
├── setup.sh                    # venv, dependencies, model download/check
├── generate.py                 # main batch synthesizer
├── config.json                 # model, output, codec, audio settings
└── .gitignore                  # ignore venv, models, temp WAV, caches

content/spelling/
├── meticulous.md
└── ...

static/audio/spelling/
├── meticulous-001/
│   ├── word.mp3
│   ├── definition.mp3
│   └── sentence.mp3
└── ...
```

### Piper integration requirements

1. Use a **currently supported, documented Piper invocation or Python API** and verify it before implementation. A supported CLI pattern is conceptually:
   `python -m piper -m en_US-lessac-medium -f /path/to/out.wav -- "Meticulous"`
   but **verify installed version, CLI flags, output behavior, and batching options instead of assuming they never change**.
2. Default to a configurable US English Piper voice such as `en_US-lessac-medium`; give instructions for installing another voice (e.g. British English). Store downloaded ONNX voice model/config files in an ignored local directory. Do not commit large models or download voice models at production page load.
3. Voice installation/setup should be explicit and reproducible: create Python venv, install dependencies, check `ffmpeg` availability, download voice assets using Piper-supported commands, and print actionable errors for missing dependencies/network during initial download.
4. Check the downloaded voice's license/model card and document any relevant distribution/attribution obligations. Avoid committing a voice model unless its licensing allows it and the user explicitly wants it tracked.
5. Input: discover `content/spelling/*.md` (including nested directories, if needed), parse frontmatter safely, and validate unique IDs and required fields. Handle UTF-8 and punctuation.
6. Output per item: `word.mp3`, `definition.mp3`, `sentence.mp3`; optionally `part-of-speech.mp3`, `origin.mp3`. **Use stable sanitized IDs for directory names**, not raw untrusted frontmatter strings. Sanitize/validate all output paths to prevent writing outside the output directory.
7. Synthesize to a temporary WAV, then use FFmpeg to encode a **mono MP3** (default 64 kbps; configurable). Preserve a suitable sample rate from the source WAV; do not hardcode an incompatible resampling configuration. Write to temporary files and atomically replace final output after success; clean temporary files on failure.
8. Reuse a loaded Piper model where practical (or use a supported batch/server interface **locally only during generation**) to avoid reloading the model for every short clip. A local, ephemeral tool used for batch production is okay; it is **not** part of the production web app.
9. Support a `--dry-run` mode; `--all`; `--id <stable-id>` for just one word; `--force`; and `--list` or equivalent. Provide `--help` descriptions and meaningful nonzero exit codes. It should work from any current working directory by resolving paths relative to the repository/script.
10. Regenerate **only changed audio**: store a manifest with per-clip fingerprints/hash from normalized spoken text, model identifier/version/config, voice settings, and encoder configuration. Skip a clip only when its output exists **and** its fingerprint matches. `--force` always regenerates it. Do not depend on modification timestamps alone.
11. Write/update an audio manifest containing IDs, relative public URLs, success/failure status, and content fingerprints. Do not leave a stale entry marked successful when its file is missing. Arrange for the Hugo JSON dataset to pick up valid audio URLs in a reliable, documented way (e.g. read a committed/generated data manifest during the Hugo build). A missing manifest/audio must not break the site build.
12. On failures, report the word ID, field, error, and summary; continue processing independent items when safe, and return a nonzero code if any requested item failed.
13. Ensure commands do not wipe unrelated files. No cleanup/deletion of old audio without an explicit, documented command or option.
14. Document how to listen to/review a small sample before running the full batch. Synthesis can mispronounce rare words, so allow per-word `pronunciation_text` overrides and regeneration. If precise pronunciation cannot be achieved with an override, document manually replacing a specific generated file and how to prevent accidental overwrites (e.g. a manual audio override flag/path).
15. Prefer minimal dependencies and avoid shell-command injection: use subprocess argument arrays, never interpolate untrusted text into a shell command.

### Developer command expectations

Make these exact or equivalently clear steps possible and document the actual implemented commands:

```bash
cd scripts/voice
./setup.sh
python generate.py --dry-run --all
python generate.py --id meticulous-001
python generate.py --all
python generate.py --all --force
```

The script should automatically discover the repo root, so it should not require `cd` to work.

## Implementation details and quality

- Keep CSS scoped to spelling bee where possible; do not regress math typography, MathJax/KaTeX (if any), routes, or answer reveal logic.
- Treat HTML/JSON content safely; avoid unsanitized `innerHTML` for vocabulary text.
- Provide keyboard-friendly submit/next behavior, sensible focus management, screen reader announcements, and accessible audio controls.
- No need for a student account or remote persistence. In-memory session state is enough; `localStorage` for optional preferences or last score is fine, but avoid storing the complete dataset unnecessarily.
- Avoid overly revealing audio filenames if convenient (use IDs rather than word spellings); this does not change the fact that all data is public on static hosting.
- In the README, explain that the website remains static, that Piper runs **only on the developer machine**, and that deploys simply upload built pages, JSON, and MP3 files.

## Verification and tests

1. Run the project's existing Hugo build and tests, and confirm they still pass.
2. Verify existing math routes, math display, `/login`, and the math answer-visibility behavior remain unaffected.
3. Verify JSON output with a test covering missing fields, apostrophes/quotes in definitions, and duplicate IDs.
4. Verify quiz flows: randomized session, no duplicate questions, audio replay, clues, correct/incorrect spelling, reveal/skip, next, results, retry missed, empty/short datasets.
5. Verify gracefully handling a missing/broken MP3 and that starting a new clip stops the previous one.
6. Add tests for voice tool frontmatter parsing, fingerprint invalidation, `--dry-run`, single-ID selection, and missing tools/model. Use a mocked synthesis runner for fast tests if needed.
7. If installed voice assets and FFmpeg are available, generate actual clips for at least one sample and validate them with `ffprobe`. If unavailable, **do not pretend synthesis succeeded**; keep working scripts and explicitly list the remaining environment prerequisites.
8. Summarize every modified/created file and provide exact local commands to generate the audio and build/deploy the site.

## Scope boundaries and decisions

- **No new separate site**; this is a new quiz section with distinct layouts in the existing Hugo site.
- **No production backend**, API keys, user accounts, score database, dynamic server-side voice synthesis, or teacher dashboard.
- Preserve the existing math Q&A logic and login exactly as found.
- Pre-generate **MP3**, not AAC, initially for maximum compatibility and easy static hosting.
- US English default voice, selectable/changeable at generation time, but a session uses the prerecorded clips consistently across devices.
- Do not block implementation on minor unspecified UI details; follow the site's existing visual conventions and document your choices.

## Reference documentation

- Piper CLI examples: https://github.com/hawkhai/piper-tts/blob/main/docs/CLI.md
- Hugo output formats: https://gohugo.io/configuration/outputs/

**Definition of done:** Existing Hugo math pages still work; `/spelling/` lets a student complete a fully interactive spelling quiz from Markdown content; MP3s are served statically; and fully functional developer-side Piper scripts under `scripts/voice/` can batch-generate, selectively regenerate, and verify those audio files.
