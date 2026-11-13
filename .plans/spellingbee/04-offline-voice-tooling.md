# Phase 4 — Offline Piper tooling

Voice-selection update: the user ran setup and installed Piper 1.8.0/PyYAML 6.0.3 plus the previous US model, then requested `en_GB-cori-high` as the default. Configuration and current voice documentation now select British female Cori with its own model-card/LibriVox references. Download Cori separately through `scripts/voice/bootstrap.py`; retain existing US assets. The original execution evidence below is historical and does not imply Cori speech has been generated or reviewed.

Verification after this change: all 30 voice tests pass in the virtualenv (including real YAML and all 249 records/996 planned clips). Installed Piper API checks pass; actual Cori download still fails in the agent session with a DNS resolution error. No real Cori audio was generated.

Status: tooling implemented and locally tested; **real dependency/model setup and speech review remain blocked by package-server DNS**. No production recordings or manifest have been generated. See [tooling instructions](../../scripts/voice/README.md) for commands, source/license references, and recovery steps. This phase's release exit criteria are not yet satisfied.

All custom voice scripts, configuration, dependencies, tests, and instructions belong under `scripts/voice/`. Only publishable audio and the Hugo-readable generated manifest live outside it.

Phase 2 implements the Hugo side of the [audio metadata contract](../../docs/spelling-content.md). Follow its exact manifest keys, source normalization, checksums, clip paths, and public provenance fields; keep the generator's full model/settings fingerprint validation in this phase.

## Planned files

| Path | Purpose |
| --- | --- |
| `scripts/voice/README.md` | Debian setup, commands, review, overrides, troubleshooting |
| `scripts/voice/requirements.txt` | Pinned Piper and safe YAML dependencies; installation still unverified |
| `scripts/voice/setup.sh` | Virtual environment, prerequisite checks, explicit voice installation |
| `scripts/voice/generate.py` | Discovery, validation, synthesis, encoding, manifest |
| `scripts/voice/common.py`, `bootstrap.py` | Shared validation/locking and supported model installation |
| `scripts/voice/config.json` | Configurable model, synthesis settings, output and encoder settings |
| `scripts/voice/.gitignore` | Models, virtual environment, temporary WAVs, caches |
| `scripts/voice/tests/` | Fast tests with mocked synthesis/encoding |
| `static/audio/spelling/<id>/` | Publishable MP3 clips |
| `data/spelling_audio.json` | Build-readable clip status and provenance |

## Setup steps

- [x] Verify Python compatibility, venv support, FFmpeg, and ffprobe. Print actionable Debian requirements without implicitly installing system packages.
- [x] Pin `piper-tts==1.8.0` and `PyYAML==6.0.3`; verify documented API against tagged sources. Implement installed-version/API checks, lazy single `PiperVoice` loading, and `synthesize_wav` calls.
- [x] Implement the supported `download_voice` API with configurable `en_US-ljspeech-high`, ignored models, staged downloads, model-card receipts, and optional checksum pins. Prefer this public-domain-dataset voice over the illustrative Lessac voice whose dataset has research-license terms; document the distinction without making blanket generated-output licensing claims.
- [x] Review the exact selected model card/dataset references; document source, checksums, recommended credit, software/model licensing distinctions, and review obligations when switching.
- [x] Implement repeatable setup and actionable dependency/download failures; document offline generation after initial setup.
- [x] Document switching voices, including British English, and consistently regenerating the set.
- [ ] Complete actual pinned dependency installation and verify the installed API/model download. Setup currently fails resolving the package server; no model was downloaded.
- [ ] Confirm real Piper synthesis works offline after successful setup.

The [maintainer's tagged Python API documentation](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/docs/API_PYTHON.md) documents loading and WAV synthesis. Installed-version verification remains an environment validation task, not something established by mocked tests.

## Generator steps

All generator items below are implemented and unit-tested with injected metadata/synthesis fixtures. Real PyYAML and Piper execution remain the separate unchecked integration tasks above.

- [x] Resolve repository paths independently of working directory; recursively discover words within parts and implement safe YAML parsing (real parser integration still pending).
- [x] Validate the complete active collection before ID selection: field types, unique IDs, UTF-8, optional fields, and the phase 2 contract.
- [x] Validate IDs and resolved output/manual-source containment, including symlinks; never derive unchecked output paths from metadata.
- [x] Support `--all`, repeatable `--id`, `--force`, `--dry-run`, `--list`, `--check`, and `--help`, with meaningful nonzero errors.
- [x] Keep list/dry-run independent of Piper/model/FFmpeg installation and free of writes/synthesis. PyYAML remains required for metadata parsing.
- [x] Plan word and every supplied clue recording using stable clip IDs; use `pronunciation_text` for the word only, without inventing origins.
- [x] Validate clue IDs/text and preserve exact normalized transcript-to-recording correspondence.
- [x] Fingerprint source text, clip identity, model/config/card checksums, package versions, synthesis settings, encoder and tool versions. Reordered stable clue IDs remain cacheable.
- [x] Skip only matching successful entries with verified output checksums; force regeneration of synthesized clips.
- [x] Implement lazy single-model loading, temporary WAV synthesis, mono configurable 64 kbps MP3 encoding and source-rate retention.
- [x] Use subprocess argument arrays, probe before atomic publication, and clean temporary files on failures.
- [x] Atomically publish statuses, relative URLs, fingerprints, checksums and provenance; preserve unrelated selected-ID entries and invalidate changed/missing outputs.
- [x] Report per-clip failures and batch summaries; return nonzero when requested generation fails, without falsely advertising old replacements as current.
- [x] Refuse concurrent writers with a shared local lock; never delete old or unrelated audio automatically.

## Manual recordings and review

Recommend explicit `manual_audio` frontmatter mappings to reviewed MP3 sources in a designated repository directory. Validate and hash each source, then publish at the normal opaque-ID destination. Manual mappings take priority even under `--force`; removing a mapping deliberately restores generated audio. Record source attribution if required.

Review one word and all its clue types before batch generation. Try `pronunciation_text` for a difficult word and regenerate its ID. If pronunciation remains unsuitable, use a manual recording and document the override. Part 01 production uses the reviewed word bank from `examples-01.txt`; do not stop at a 12-word starter set for the final part release.

## Planned commands

These CLI interfaces are implemented and covered by isolated tests. Real-bank list/dry-run currently fail with an actionable missing-PyYAML message; complete setup before executing the production workflow:

```sh
./scripts/voice/setup.sh
scripts/voice/.venv/bin/python scripts/voice/generate.py --list
scripts/voice/.venv/bin/python scripts/voice/generate.py --dry-run --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --id sb-0001
scripts/voice/.venv/bin/python scripts/voice/generate.py --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --all --force
scripts/voice/.venv/bin/python scripts/voice/generate.py --check --all
```

Also support `cd scripts/voice`, activate `.venv/bin/activate`, then run `python generate.py ...` as requested in the brief.

## Verification evidence and remaining review

- 30 voice-tool tests: 28 passed, 2 skipped because PyYAML is not installed. Coverage includes dry-run/no writes, changed text/profile/files, manual priority, atomic failures, concurrent writers, staged bootstrap downloads, checksum pins, and repeated setup.
- The encoder test writes synthetic PCM through a fake synthesizer and uses real FFmpeg/ffprobe to verify a mono 22050 Hz MP3 and failed-publication preservation. It is not a real speech test.
- `bash -n scripts/voice/setup.sh` and `generate.py --help` pass, including help from an unrelated working directory.
- All 45 existing tests pass (20 Python/Hugo, 7 Node preview, 18 Node quiz). Root, subpath, and production Hugo builds pass without warnings. Every newly published root/subpath file is byte-identical to phase 3; earlier build directories only contain extra obsolete fingerprinted assets. No math/login/frontend source changed.
- Git ignore checks confirm environments/models/cache/scratch files are ignored, while publishable MP3s, `data/spelling_audio.json`, and explicit manual recording sources remain trackable.
- [ ] Install dependencies and rerun tests with the virtualenv so real YAML safety and all 249 source records/996 planned clips are exercised.
- [ ] Generate one real word and its clues, inspect/listen, rerun to confirm skips, and edit one clue to confirm selective synthesis.
- [ ] Review pronunciation overrides/manual recording workflow with real samples, then generate and listen to the complete Part 01 bank.
- [ ] Run `--check --all` before Hugo builds and commit reviewed MP3s plus the manifest. These publishable assets remain unignored.

## Exit criteria

Tools synthesize offline after setup, work from any directory, regenerate only changed clips, preserve overrides, and publish accurate availability. Tests run with mocked synthesis. Probe and listen to actual generated samples when models can be installed; otherwise report exact remaining prerequisites without claiming synthesis success.
