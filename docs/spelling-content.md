# Spelling word banks

Each part is a Hugo branch bundle. The part's `_index.md` sets `type: spelling`, `layout: part`, `spelling_part: true`, a unique `part_id` such as `part-01`, and `outputs: [HTML, SpellingWords]`. Vocabulary records live below that part, normally in its `words/` directory. Nested folders are supported. Membership comes from the enclosing part.

The part's generated JSON endpoint is `/spelling/part-01/words.json`. It contains only that part's records, sorted by immutable ID. The page loads it once and independently shuffles its complete preview. Source filenames and titles are editorial; audio identity comes from IDs.

## Add a word

Copy an existing word's Markdown file, allocate an unused global ID, and edit its clues. Keep `type` and `build` options as shown so words remain available to the JSON builder without producing individual HTML pages:

```yaml
---
title: "queue"
type: "spelling-word"
id: "sb-0250"
word: "queue"
build:
  render: never
  list: always
  publishResources: false
definitions:
  - id: primary
    text: "A line of people waiting for their turn."
sentences:
  - id: primary
    text: "We joined the queue for the bus."
parts_of_speech:
  - id: primary
    text: "noun"
---
```

Use YAML frontmatter and nonempty text. Word IDs match `sb-` followed by at least four digits; never renumber existing records. Each required clue list must contain at least one `{id, text}` object. Clue IDs start with a lowercase letter and otherwise contain lowercase letters, digits, or hyphens. Keep them stable when reordering clues. Additional definitions and examples use additional IDs, not replacement numbering. Sentences must contain the target spelling as a complete word, ignoring case.

Optional fields are `difficulty` (integer 1–3), `pronunciation_text` (the word's spoken form), `origins` (a list of verified origin clues), and `manual_audio` (a map from stable clip keys to reviewed repository MP3 sources). Unverified origins should be omitted. No answer variants, student responses, correctness flags, or grades are used: students spell aloud and reflect on elapsed time.

## Shared languages of origin

Use language names, not modern countries, for etymology. All **249 records** now have two original example sentences and sourced, original origin explanations. The first ten-word pilot remains unchanged. Review of the remaining 239 records added 239 examples, 48 useful second definitions, and 16 additional part-of-speech clues. Across the complete bank, that makes 53 additional definitions and 17 additional part-of-speech clues. Narrow classroom meanings retain one definition rather than gaining an artificial synonym. Primary clue text and IDs remain unchanged so existing recordings stay current.

The catalog now contains 22 shared language labels. Immediate borrowing, older ancestry, and English word formation are distinguished in each explanation; related languages are not treated as a list of modern countries. Merriam-Webster entries and their root-word histories were consulted, with Online Etymology Dictionary sources where additional formation history was needed. Examples and explanations are newly written rather than copied dictionary examples. Source URLs are retained with every record. `everything` uses its verified etymology entry where the dictionary page could not be retrieved.

Uncertainty is retained: `bully` has an explanation of its probable Middle Dutch connection but no definitive language label or origin-audio claim. `ticket` includes the attested Middle Dutch ancestry of its French verb family. `classic` explains alternative French/direct Latin routes; `typhoon` explains its mixed Arabic/Greek history and Cantonese influence; `chocolate` does not give a disputed component analysis as certain. English compounds and inflections explain their formation rather than inventing a foreign borrowing of the whole word.

Canonical names live in `data/spelling_origin_languages.json`:

```json
{
  "french": {"text": "French"},
  "latin": {"text": "Latin"}
}
```

Reference them from a word's YAML frontmatter:

```yaml
origin_languages: [french, latin]
origin_explanation: "Borrowed from French suite, with older Latin ancestry in a verb meaning to follow."
origin_sources:
  - "https://www.merriam-webster.com/dictionary/suite"
  - "https://www.merriam-webster.com/dictionary/suit"
```

The language list is ordered, accepts multiple distinct catalog IDs, and rejects unknown IDs. Sources must be nonempty HTTPS URL lists whenever a language or explanation is supplied. `origin_explanation` is optional nonempty plain text: explain the borrowing chain, distinguish immediate language from earlier ancestry, and retain uncertainty. For example, `bored` is labelled English with an explicit warning that the deeper history of its boredom sense is uncertain. `knife` does not assert that a possible Old Norse borrowing is certain. `pitch` does not confuse its sound-related sense with the unrelated tar-like substance. Each reviewed word retains dictionary source links in frontmatter.

Hugo resolves catalog references into the JSON `origins` array, preserving its `{id, text, audio}` shape. `origin_explanation` and `origin_sources` are separate JSON fields. During active questions, students can play the language names but see neither the names nor the explanation/source links; teachers see them. Explanations render as literal text, not Markdown or HTML, and have **no playback control or synthesized recording**.

Every word referencing `french` uses the same `audio/spelling/shared/origins/french.mp3`. Its manifest entry is `clips.shared["origins/french"]`, using the same status/text/fingerprint/checksum fields as word clips. Hugo checks its bytes and applies the hosting prefix once. Language recordings are generated once per referenced catalog ID, not once per word or language combination. Older word-specific `origins` clues remain supported with their existing audio paths, but cannot be combined with `origin_languages` on one record; use the shared form for new language labels.

The generator's `--id` mode includes shared recordings needed by that word, and `--all` deduplicates them across the bank. Explanation/source edits do not schedule TTS. Changing one canonical language name invalidates its one shared clip. Existing `manual_audio` keys remain word-specific; they cannot override a shared language per word. Detailed commands are in the [voice instructions](../scripts/voice/README.md#shared-language-recordings).

## Part 01 editorial decisions

The source remains `.plans/spellingbee/examples-01.txt`. Its 251 comma-separated entries become 249 unique words after removing repeated `protein`, `offensively`, and `punctuation`, and splitting `accommodate accomplished`. IDs follow first appearance in that normalized source.

- `Entrepreneur` becomes `entrepreneur`; `February` retains its proper-name capitalization.
- `neighbour` retains its supplied British spelling; it is not silently changed to `neighbor`. The source mixes regional vocabulary, and each record preserves its intended written form.
- `biscuit` preserves its original American bread meaning and recording as the primary clue. The full review adds the British crisp-baked-food sense and a matching example, appropriate to the selected Cori voice without overwriting the existing recording.
- `affectively` retains its emotion-related meaning rather than being changed to `effectively`; `headquarter` remains a verb rather than being changed to the noun `headquarters`. See [Merriam-Webster: affective](https://www.merriam-webster.com/dictionary/affective) and [headquarter](https://www.merriam-webster.com/dictionary/headquarter).
- `intermezzo` uses a short musical-piece meaning; see [Dictionary.com: intermezzo](https://www.dictionary.com/browse/intermezzo). Definitions and classroom examples in this repository are newly written rather than copied dictionary entries.
- Origin explanations are sourced across all 249 records, with uncertainty explicitly qualified or a language label omitted when necessary. The original 996 Cori recordings pass fingerprint/checksum checks. The complete enrichment adds 319 word-specific clips and 22 shared language clips, not replacements for those 996, for 1337 planned recordings overall. Listen to the new examples, meanings and language names before publication; written content does not establish pronunciation quality.

## Build-time audio interface

The [offline voice tooling](../scripts/voice/README.md) writes `data/spelling_audio.json`; Hugo only reads it. The user's original recordings are present; new enrichment clips still need incremental generation and listening review. No manifest is needed to build the site. An unavailable recording is serialized as `{"available": false}`. A valid recording also exposes a base-URL-aware `url` and its `provenance`.

The manifest contract is:

```json
{
  "schema_version": 1,
  "voice": {
    "model_id": "en_GB-cori-high",
    "model_sha256": "64 lowercase hexadecimal characters",
    "model_config_sha256": "64 lowercase hexadecimal characters",
    "piper_version": "the tested package version",
    "settings_fingerprint": "the generation settings fingerprint"
  },
  "clips": {
    "sb-0001": {
      "word": {
        "status": "success",
        "source_text": "suite",
        "fingerprint": "64 lowercase hexadecimal characters",
        "output_sha256": "64 lowercase hexadecimal characters",
        "url": "audio/spelling/sb-0001/word.mp3",
        "provenance": "generated"
      }
    }
  }
}
```

This example documents the shape; it is not a successful recording. Manifest fingerprints and output checksums must be actual SHA-256 hashes. Stable clue keys are `definitions/primary`, `sentences/primary`, `parts-of-speech/primary`, and `origins/primary`, with `primary` replaced by the clue's ID. Their URLs add `.mp3` beneath `audio/spelling/<word-id>/`. Provenance is `generated` or `manual`. Store paths without a leading slash, domain, or hosting subpath.

Hugo advertises a recording only if the manifest version/entry is usable, status is successful, source text matches, the URL is exactly the expected path, hash fields are valid, the static file exists, and its checksum matches. Source normalization trims outer whitespace and collapses internal ASCII spaces, tabs, CR, and LF to one space. The word clip uses `pronunciation_text` when supplied; clues use their own text. Editing one clue invalidates that clue's availability immediately, before regeneration. The generator must separately validate full synthesis fingerprints and reject inconsistent voice settings before deployment; Hugo cannot infer a model/config change from spoken text alone.

Only the documented public voice fields are exported into quiz JSON. Local model paths and manual recording source paths are not published there. Publishable MP3s and the manifest stay trackable in Git; models and temporary production files do not.

## Timed verbal practice

Start Quiz independently shuffles the words with available pronunciation audio and selects up to 10. A part with fewer recordings explains the smaller count; a part with no recordings keeps Start Quiz disabled. The complete word preview is removed from the active page while questions run.

Students hear recordings without seeing written words or clue transcripts. Teachers see both, based on a read-only check of the existing login key. Teacher/student changes update text without restarting the timer. Clues support separate recordings for every entry. Missing recordings show disabled controls; playback failures offer replay and allow continuing. Starting a clip stops the previous one; transitions, completion, and leaving stop playback.

Question timing starts on activation and includes listening, replay, thinking, and background time. The display shows elapsed `mm:ss.s`, not a countdown. Timestamp differences keep timing independent of interval throttling. The clock uses monotonic time while visible and reconciles wall time over hidden periods to include suspension on platforms where the monotonic clock pauses during sleep. Backward wall-clock changes never create negative durations; foreground wall-clock changes do not alter timing. Changing system time while the page is hidden can still affect that reconciliation, and physical-device sleep behavior remains a device-test item. These durations support personal reflection, not precision benchmarks or grading.

Next Question records a question once. Finish Quiz records the final question and lists all selected words in question order. Displayed durations use rounded cumulative boundaries so they add up to the total shown at the bottom. Start New Quiz returns to a newly shuffled preview and reuses the loaded data. There is no persistence or resume after refresh/leaving; restoring a page from browser history starts at the preview rather than resuming an old timer.

## Checks

```sh
hugo
hugo --environment production --baseURL https://example.org/practice/
python3 -m unittest discover -s tests -p '*_test.py' -v
node tests/spelling_preview_test.cjs
node tests/spelling_quiz_test.cjs
node tests/auth_regression_test.cjs
```

The tests use temporary Hugo sites, mock audio bytes for metadata checks, and a fake-clock/DOM/audio harness for deterministic quiz behavior. They do not synthesize real word recordings. The Node tests require Node.js only for development, not static hosting. `site_release_test.py` adds published-output validation and optional offline Chrome fixtures with mocked fetching/playback; missing Chrome or denied socket operations explicitly skip browser checks. Earlier transient native MP3 tone checks do not replace real iOS/Android gesture playback and screen reader verification. See the [release checklist and evidence](spelling-release.md) for exact limitations, remaining gates, and the existing login-page subpath-link exception.
