# Speech speed option

## Goal

Allow voice generation to use a requested speech rate such as 90% or 95%, while preserving the configured rate of 100% by default. The rate applies consistently to generated word and shared language recordings and participates in the audio fingerprints.

## Implementation

- [x] Add a validated `--speed` percentage to `scripts/voice/generate.py`; default to 100 and support a practical 50–200% range.
- [x] Convert speed percentage to Piper `length_scale` (the inverse rate), so 90% uses `100 / 90` and 100% retains the configured setting.
- [x] Apply the option to synthesis configuration before dry-run/check/generation so fingerprints and cache decisions agree.
- [x] Document the 90% full-bank force regeneration and subsequent read-only check.
- [x] Keep the change focused; rely on user audio review for listening validation.

## Recommendation

Try `--speed 90` on one word and listen before the full rebuild. If it sounds right, run `--all --force --speed 90`, then `--check --all --speed 90`. The `--force` run replaces generated recordings; explicitly mapped manual recordings remain protected by existing behavior.
