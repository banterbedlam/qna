# Phase 2 — Vocabulary, JSON, and audio contract

Status: implemented for all 249 normalized Part 01 words. Phase 3 now reuses this data for timed questions, role-aware text, playback, and results. Real recordings and listening review remain phase 4 work. The authoring and concrete manifest contract are documented in [spelling-content.md](../../docs/spelling-content.md).

## Source format

Recommend branch bundles such as `content/spelling/part-01/_index.md` with vocabulary records in `content/spelling/part-01/words/<slug>.md`. Give part pages an explicit part type and records an explicit vocabulary type. Derive membership from the enclosing part, not duplicated JavaScript lists. Recursive discovery must distinguish records from part/listing pages. Suppress unnecessary individual word HTML only after confirming records remain available to Hugo; excluded-math cascade settings may remove them from the dataset.

| Field | Validation |
| --- | --- |
| `id` | Required immutable unique string, pattern `^sb-[0-9]{4,}$` |
| `title`, `word` | Required nonempty strings; neither becomes the quiz page title |
| `difficulty` | Optional editorial integer 1–3; no difficulty selector in this flow |
| `definitions` | Required nonempty list of plain-text clues with stable per-word clue IDs |
| `sentences` | Required nonempty list of plain-text examples with stable IDs; each contains the target word |
| `parts_of_speech` | Required nonempty list of plain-text labels with stable IDs |
| `origins` | Optional list of verified plain-text clues with stable IDs; omit when uncertain |
| `pronunciation_text` | Optional override for the word pronunciation recording |
| `manual_audio` | Optional map from stable clip keys to reviewed repository MP3 sources |

Represent repeated fields as objects such as `{id: primary, text: "A sample definition."}`. Clue IDs must be unique within a field and path-safe. This supports the requested Definition(s), Example Sentence(s), Part of Speech(s), and Origin(s) while giving each transcript a matching recording that does not change identity when reordered. Do not combine unrelated word senses without pairing appropriate examples and part-of-speech labels. No accepted-answer metadata is needed for a quiz without typed answer checking.

The word and clue data support listening and verbal practice only. Do not add student-answer fields, correctness flags, grades, time thresholds, or speech-recognition metadata. Session results contain question order, word identity, and elapsed duration rather than an assessment of the student's spoken spelling.

## Steps

- [x] Prepare Part 01 from [examples-01.txt](examples-01.txt), preserving the source file. Its 251 entries become 249 unique words after splitting the merged entry and removing duplicates.
- [x] Keep `affectively` with its emotion-related sense and `headquarter` as a verb; normalize `entrepreneur`, retain `February` and `neighbour`, and document regional senses without silently replacing words.
- [x] Convert the complete bank to Markdown with permanent global IDs, original definitions/examples, and parts of speech; omit unverified origins.
- [ ] Listen to actual synthesized pronunciations and finish the playable-audio release gate in phase 4. Written content and metadata tests do not establish pronunciation quality.
- [x] Validate record fields/types, globally unique word IDs, stable clue IDs, and valid part membership in Hugo with source filenames in errors.
- [ ] Apply the same contract in the voice tool during phase 4.
- [x] Configure a per-part JSON output at `/spelling/part-01/words.json`, retaining HTML and unrelated outputs.
- [x] Serialize the complete object with Hugo JSON encoding and sort by stable ID; keep the word list out of JavaScript source.
- [x] Define the versioned envelope with part metadata, words, structured clue arrays, and per-clip availability/URL. Export only public voice provenance fields.
- [x] Fetch the current part's generated permalink once per page lifetime, retry failed requests, and validate the response's part identity and unique word IDs.
- [x] Independently shuffle a copy of all published words for the preview and show total/playable recording counts. Empty collections and fetch errors have clear states.
- [x] Reuse the loaded dataset for quiz selection/restart and explain shortened playable sessions during phase 3.
- [x] Read optional `data/spelling_audio.json`; no manifest means unavailable recordings without a build failure.
- [x] Advertise only successful clips with the exact expected static path, current source text, valid fingerprints/checksums, an existing file, and a matching file checksum. Generated URLs respect subpaths.
- [x] Reject stale pronunciation overrides and changed clue text; use normalized source text alongside the full fingerprint. Full model/settings invalidation remains the phase 4 generator's responsibility.
- [x] Test field errors, duplicate word/clue/part IDs, quotes/UTF-8, nested records, part isolation, plural clues, missing/invalid metadata, absent files, checksums, stale clips, and frontend preview recovery.

## Audio contract

Use `audio/spelling/sb-0001/word.mp3` and stable clue paths such as `definitions/primary.mp3`, `sentences/primary.mp3`, `parts-of-speech/primary.mp3`, and `origins/primary.mp3`. Require recordings for all published definitions, sentences, and part-of-speech clues before release; origins are recorded when verified and supplied. Missing clips still degrade gracefully at runtime. Word/clue IDs avoid displaying written answers in network filenames but do not make a public static dataset secret.

The generator alone writes the manifest; Hugo reads it. Each clip records field, source signature, full fingerprint, output checksum, relative URL, success/failure, and generated/manual provenance. Record model/encoder provenance without local absolute paths. Preserve unrelated entries during selected-ID generation.

A missing or failed clip must not be marked available even if an old recording remains. Configuration changes invalidate generation fingerprints; pre-deploy checks must flag mixed or stale voice settings after partial regeneration. Do not advertise one standardized voice when the published set is inconsistent.

## Exit criteria

Development and production builds generate valid per-part JSON. Part 01 preview matches its published word bank; an active student question contains neither target nor transcript in its rendered DOM or accessible labels. Teacher questions and completed results show the requested text. Missing audio is harmless to builds; stale clips are not advertised as current.

## Verification and remaining gates

Root and production `/practice/` builds pass without warnings; no individual word HTML is generated. Existing math/login HTML matches phase 1 byte-for-byte. Twenty Python/Hugo fixture tests and seven Node preview tests cover the contract and preview behavior. Mock audio fixtures verify hashing and availability only, not real MP3 synthesis.

Headless Chrome checks use the actual generated 249-word JSON through a local fetch fixture, since the session does not permit a temporary HTTP listener. Student/teacher previews, fetch-error retry, blocked localStorage, unique randomized entries, accurate counts, and narrow-window overflow checks pass. Phase 3 now also verifies active-question visibility and timing. Real word audio and pronunciation review await phase 4.
