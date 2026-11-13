# Math Practice

A small static Hugo site for elementary math word-problem practice. Students can read the questions without JavaScript. Teachers can manually visit `/login/`, enter the toy credentials, and see each answer directly beneath its question.

This project intentionally uses client-side-only teacher login. It is not real security: the credentials and answers are present in the static site files by design.

## Requirements

- Hugo `v0.161.1` was used to build and test this site.
- The Hugo config enables Goldmark passthrough math delimiters for `$$...$$`, `\[...\]`, and `\(...\)`.
- KaTeX `0.16.22` is loaded in the browser from jsDelivr to render math in questions and answers.

## Run Locally

```sh
hugo server
```

Then open the local URL Hugo prints, usually `http://localhost:1313/`.

## Production Build

```sh
hugo
```

The static output is written to `public/`.

## Static Hosting Notes

Deploy the generated `public/` directory to any ordinary static host. For Nginx, a simple static root works well:

```nginx
location / {
    try_files $uri $uri/ =404;
}
```

The login page is generated at `/login/`. Most static hosts handle `/login` to `/login/` redirects automatically when directory indexes are enabled.

## Spelling Bee

Visit `/spelling/` to browse spelling practice parts, or `/spelling/part-01/` for the first part. The section supports ungraded verbal practice: students will listen, spell aloud, and review the time they spend on each question.

Part 01 includes a shuffled preview of 249 words, with definitions, example sentences, and parts of speech supplied by a Hugo-generated JSON word bank. A quiz randomly selects 10 words with available pronunciation recordings, times each question, and finishes with the ordered words, individual times, and total time. Students spell aloud; teachers using the existing login can see the words and clue transcripts during questions. There is no answer-entry form, voice recording, or automatic grading.

The user has generated the original **996 Cori recordings**, making all 249 words playable. The complete bank has now been reviewed: every word has two examples and a sourced origin explanation, with extra definitions only where useful. The remaining 239-word review adds 239 examples and 48 definitions while preserving the original ten-word pilot. Full-bank enrichment plans 341 new recordings in total; existing audio is reused. The 22 shared language names are each spoken once and reused across words; origin explanations are teacher-visible text only, with no TTS. Run the generator incrementally and review the new clips before release. Shorter recorded word banks use the available count and explain this before starting. Refreshing or leaving ends an in-memory session; Start New Quiz returns to the preview without reloading.

See [Spelling word banks](docs/spelling-content.md) for the content format, editorial decisions, audio metadata contract, and validation commands.

Offline Piper tooling is available under `scripts/voice/`, defaulting to British female `en_GB-cori-high`. For a fresh installation, run `./scripts/voice/setup.sh`, generate and review a sample, then generate the bank and validate it with `scripts/voice/.venv/bin/python scripts/voice/generate.py --check --all` before building. The current workspace already has the dependencies, model, and original recordings. See [voice setup, commands, and review](scripts/voice/README.md). Generated MP3s are ignored by Git; `static/audio/spelling/.gitkeep` preserves the directory. The generated manifest remains eligible for Git; models and environments are ignored. Generate audio locally before deployment. Hugo deployment requires no Python or Piper.

Implementation progress is tracked in `.plans/spellingbee/README.md`.

### Verification and Release

See [Spelling Bee release checks](docs/spelling-release.md) for repeatable tests, the implementation file inventory, known hosting limitations, and remaining audio/device acceptance gates. A successful build without recordings is not a playable quiz release. Question times include listening, replays, and background time; there is no countdown or pause, and results are for self-reflection, not grading. Teachers log in at the unchanged `/login/` page, then navigate from Math to Spelling.

```sh
python3 -m unittest discover -s tests -p '*_test.py' -v
node tests/auth_regression_test.cjs
node tests/spelling_preview_test.cjs
node tests/spelling_quiz_test.cjs
python3 -m unittest discover -s scripts/voice/tests -v
```

Development checks need Hugo, Python, and Node.js; optional browser checks need an allowed Chrome/Chromium installation. Missing/blocked browser and PyYAML checks report skips rather than proving release readiness. Deployment remains static and needs none of these development tools.

## Teacher Login

- URL: `/login/`
- Username: `bebek`
- Password: `kwekkwek`

Successful login stores only `math-practice.teacher-auth = true` in `localStorage`, with no expiry. Logout clears that value and reloads the current page.

## Exercise Groups

Exercises are stored as Hugo branch bundles:

```text
content/math/lcm-and-gcf/lcm-and-gcf-01/_index.md
content/math/lcm-and-gcf/lcm-and-gcf-01/001.md
content/math/lcm-and-gcf/lcm-and-gcf-01/002.md
```

The home page lists Math topics and links to Spelling. `/math/` lists topics, each topic lists its practice sets, and each set lists its questions. The group `_index.md` provides the set title and description on its topic page. See [Content folder structure](docs/content-structure.md) for the hierarchy and instructions for adding topics and sets.

To keep a group and all of its Q&As out of generated output, add current Hugo build options to that group `_index.md`:

```yaml
build:
  render: never
  list: never
cascade:
  build:
    render: never
    list: never
```

See `content/math/lcm-and-gcf/not-ready-sample/_index.md` for an example.

To keep just one Q&A out of generated output while leaving its group visible, add build options to that question file:

```yaml
build:
  render: never
  list: never
```

See `content/math/lcm-and-gcf/lcm-and-gcf-01/not-ready-question.md` for an example.

## Add an Exercise

See [Creating math questions and answers](docs/math-question-authoring.md) for the complete content format, verification rules, and a reusable prompt to give another chat along with an example question.

Create a new Markdown file inside a group folder, such as `content/math/lcm-and-gcf/lcm-and-gcf-01/021.md`:

```markdown
---
title: "Garden Rows"
weight: 7
topic: "private-note"
answer:
  simple: |
    **12 rows.**
  detailed: |
    Explain the steps here. Math like \(3 \times 4 = 12\) is supported.
---

Write the student-facing word problem here.
```

Use the Markdown body for the question. Put teacher answers in the same file under `answer.simple` and/or `answer.detailed`. The `topic` field is private metadata and is not shown to students.
