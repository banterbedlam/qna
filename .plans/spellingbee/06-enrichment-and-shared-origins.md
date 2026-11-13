# Phase 6 — Editorial enrichment and shared language audio

User-confirmed scope: start with the first ten stable IDs (`sb-0001`–`sb-0010`) for review, not all 249 records. Use **Language(s) of origin**, not countries. Add another definition only when it introduces a useful, supported sense; add another original example sentence. Never invent an extra meaning to fill a quota.

## Implementation sequence

1. Preserve existing IDs, primary clues, recordings and fingerprints. Research each sample word's senses and etymology using dictionary sources. Retain uncertainty explicitly and avoid assigning unrelated meanings' etymologies to the selected sense.
2. Add a canonical `data/spelling_origin_languages.json` catalog keyed by safe language IDs. Words reference `origin_languages`; each word can have multiple references, one text-only `origin_explanation`, and HTTPS `origin_sources` for editorial provenance. Catalog language names are the only new origin text synthesized. Explain immediate borrowing vs older ancestry rather than implying a modern country owns the word.
3. Extend Hugo validation/JSON to resolve references into the existing `origins` clue array. Export explanation/source fields separately; no local source paths. Retain legacy word-specific `origins` records, but reject simultaneous legacy/new origin forms. Missing shared clips remain unavailable without breaking existing word playback.
4. Use one shared clip identity per language: manifest `clips.shared["origins/french"]` and `audio/spelling/shared/origins/french.mp3`, independent of word IDs. Include each referenced language once per batch; selected-word generation/check includes its shared dependencies. A voice/settings change invalidates shared clips in the same way as other generated clips. Existing word fingerprints must remain unchanged.
5. Render language play buttons for both roles. Keep language names, explanation and source links teacher-only during questions, consistent with existing clue visibility. Render explanations as literal text, never unsafe HTML; provide no explanation playback button. Legacy origin clue support remains compatible.
6. Add focused Python/Hugo, generator and Node tests for deduplication, multiple languages, invalid catalog/references, selected-word dependencies, exact shared URLs/subpaths, text-only explanation changes, student hiding/teacher visibility and unchanged existing audio. Run existing suites and root/subpath builds.
7. Document authoring and incremental regeneration. Do not regenerate the user's existing bank or synthesize the new batch without a separate request. Use dry-run/check evidence to identify only new clips and preserve existing successes.

## Recommendations and review gates

- Prefer language names such as French, Latin and Old Norse, not country labels. Historical English stages are valid language labels; disputed deeper origins may remain unassigned.
- Keep etymology explanations short, original and sourced; omit unsupported claims. Explain uncertainty rather than replacing it with a confident guess.
- Keep the language catalog small and canonical. A spelling change to one catalog label invalidates that shared clip, not each word's other recordings. Explanation/source edits never schedule TTS.
- Keep manual overrides word-specific for existing clips; do not introduce ambiguous per-word overrides for a shared language name.
- After implementation, review the ten records before expanding to the other 239 words. Generate new clips incrementally, listen to the new language names and examples, then run `--check --all` before publishing.

Status: planned before code changes, now implemented for the user-approved first ten words. Generation/listening of the new clips is deliberately left to the next run, not performed as part of the edit.

## Implemented and verified

- [x] First ten records have a second original example and sourced origin information. Added useful second senses for suite, depth, wrong, laugh and pitch, plus laugh's noun clue. Other definitions and every primary clue remain unchanged. Possible/unknown etymologies are explicitly qualified.
- [x] Seven canonical language labels resolve through the shared catalog; French and Latin are reused across multiple words, including suite and attic.
- [x] Hugo exports multiple resolved origin clues plus text-only explanation/source fields. Teacher-only rendering includes explanation and source links, removes them in student mode, and provides no explanation audio control.
- [x] Shared generation is deduplicated and selected-word commands include dependencies. Explanation edits produce no TTS; changed canonical labels invalidate only the shared recording. Legacy word-specific origins remain supported.
- [x] 91 tests pass: 22 data/Hugo, 3 output, 5 auth, 7 preview, 20 quiz and 34 voice-tool tests. Five browser methods explicitly skip because Chrome socket operations are denied; new physical/browser assertions are not claimed as verified.
- [x] Production root/subpath builds pass without warnings and retain 249 playable pronunciations. The real dry-run skips all 996 existing recordings and plans exactly 23 new clips (five definitions, ten sentences, one part-of-speech, seven shared languages). Existing production manifest/audio are not regenerated by this work.
- [ ] Review the enriched ten-word content, generate incrementally with `--all`, listen to the 23 new clips, and run `--check --all` before publishing. The latter will correctly report these clips missing until generation is complete.
- [x] The user requested expansion after the pilot; [phase 8](08-complete-word-review.md) completes editorial review of the other 239 words. The pilot counts above are historical; full-bank totals and incremental generation are documented there.
