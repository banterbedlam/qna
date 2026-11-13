# Complete the remaining 239-word review

The user requests the same editorial review for `sb-0011`–`sb-0249`, following the approved first ten records.

## Steps

1. Snapshot existing content/manifest metadata for regression comparison, without touching recordings. Review dictionary senses and word histories, following root entries for English derivatives/inflections where needed.
2. Add one original, age-appropriate second sentence per remaining word, preserving the target spelling. Add another definition only where a distinct, useful sense is supported; update the part-of-speech clues only when that added sense needs it.
3. Add concise, sourced language-of-origin explanations. Distinguish English word formation, immediate borrowing and older ancestry. Preserve uncertainty, and omit language labels when no defensible origin is established. Extend the existing shared language catalog only as needed.
4. Preserve all existing word/clue IDs, text and audio fingerprints unless a factual correction is essential and explicitly documented. No unsolicited synthesis or model changes.
5. Validate every record through Hugo and the voice discovery pipeline, extend coverage for full-bank enrichment, run focused/regression tests and root/subpath builds, then dry-run generation to report exactly what will be reused and added.
6. Update the authoring/review documentation with findings and exact incremental-generation commands. Keep pronunciation listening, physical-device checks and final publication as explicit user review gates.

## Recommendations

- Do not force a second definition for narrow classroom meanings or introduce technical/violent senses merely to fill a quota.
- English derivatives and compounds need explanations of their formation, not a guessed modern country or a misleading single ancestral language.
- Spelling origin and regional spelling are different: preserve `neighbour`, `February`, `affectively`, and the verb `headquarter`.
- Shared language recordings remain one per canonical label across all 249 words; explanations and sources never become TTS inputs.

Status: editorial review implemented for all 239 remaining records; no new audio synthesized. The first ten records are unchanged.

## Review results

- Added 239 original second examples, 48 distinct useful definitions and 16 part-of-speech clues. Other definitions remain unchanged. All 249 words now have two examples and a sourced plain-text origin explanation.
- Consulted Merriam-Webster word entries and root histories, with Online Etymology Dictionary entries for additional formation history and the inaccessible `everything` dictionary entry. Each word retains its actual source URLs. Dictionary examples were not copied into the new sentences.
- Extended the catalog by 15 labels to 22 shared recordings. Etymology notes distinguish compounds/inflections, borrowing chains and older roots. The probable Middle Dutch history of `bully` stays in its explanation without a definite language/audio claim; `ticket` supplies the attested Middle Dutch reference. Uncertain histories for `classic`, `chocolate`, `necessary` and others remain qualified rather than invented.
- Confirmed against a pre-edit metadata snapshot that all existing word/title/ID/build/override fields and every existing clue are preserved, and the original ten enriched records are identical. No model, runtime, quiz, teacher-theme or auth code changed.
- Full planned bank: 1337 clips (996 originals, 53 additional definitions, 249 second examples, 17 additional part-of-speech clues, and 22 shared labels). The remaining-word review adds 318 clips beyond the pilot's 1019 plan.
- The current real dry-run skips all 996 original recordings and plans 341 new clips, including the 23 pilot clips not yet generated. Explanation/source edits are not synthesis inputs. The manifest and MP3s were not rewritten by this review.
- Verification: 92 tests pass (23 data/Hugo, 3 output, 7 preview, 20 quiz, 5 auth, 34 voice); 5 browser methods skip because this environment denies Chrome socket operations. Production root/subpath builds pass without warnings and all 249 word recordings remain playable.

## Remaining release work

- [ ] Generate incrementally with `scripts/voice/.venv/bin/python scripts/voice/generate.py --all`, without `--force`.
- [ ] Listen to the new examples, definitions and language names. Rare language names such as Guugu Yimidhirr particularly need human pronunciation review.
- [ ] Run `scripts/voice/.venv/bin/python scripts/voice/generate.py --check --all` after generation, then rebuild Hugo. Before generation it should correctly report the pending enrichment clips as missing.
- [ ] Complete the previously documented physical-device, screen-reader and deployment checks. Editorial review does not establish audio quality or publication readiness.
