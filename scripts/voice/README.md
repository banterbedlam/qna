# Offline Spelling Bee recordings

Developer-only Piper tooling turns the vocabulary Markdown into static mono MP3s. Hugo never runs Python, downloads a model, or synthesizes speech. Commit reviewed `static/audio/spelling/` recordings and `data/spelling_audio.json`; deploy the ordinary Hugo `public/` output.

## Current verification status

The implementation targets **piper-tts 1.8.0** and **PyYAML 6.0.3**. Its Piper calls were checked against the [1.8.0 Python source](https://github.com/OHF-Voice/piper1-gpl/tree/v1.8.0/src/piper) and [documented API](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/docs/API_PYTHON.md). Setup also checks the installed version and API before downloading a voice.

Python 3.13.5, FFmpeg/ffprobe 7.1.5, Piper 1.8.0, PyYAML 6.0.3 and installed API checks are verified. After an initial agent-side DNS failure, the user installed British female Cori, listened to the suite sample, and generated the original 996 recordings. All 249 word pronunciations remain current and playable. The previous US model is retained locally, not renamed or reused as Cori. Full listening/device review remains a release gate; the additional enrichment recordings have not been generated yet.

If dependencies are already installed, download/check only the newly selected voice without reinstalling packages:

```sh
scripts/voice/.venv/bin/python scripts/voice/bootstrap.py
```

Alternatively rerun `./scripts/voice/setup.sh`. After the Cori download succeeds, generate one sample with `scripts/voice/.venv/bin/python scripts/voice/generate.py --id sb-0001` and listen before starting a full batch.

Subsequent user setup/generation completed: Cori is installed and the original 996 recordings exist and match the current fingerprints/checksums. The user listened to the suite sample. The full 249-word enrichment now adds 341 pending clips; these have not been synthesized by the content edits. Earlier setup failures below describe troubleshooting history, not missing dependencies in the current workspace.

## Setup

Use Linux/Debian, Python **3.10+**, its `venv` module, and FFmpeg with `libmp3lame` plus ffprobe. Install system prerequisites yourself if needed:

```sh
sudo apt update
sudo apt install python3 python3-venv ffmpeg
./scripts/voice/setup.sh
```

Setup creates an ignored `.venv`, installs the pinned direct dependencies, saves resolved packages to ignored `environment.txt`, and uses Piper's supported `download_voice` function. It downloads the configured model, configuration, and model card, then records SHA-256 checksums and license references in an ignored `<voice>.assets.json` receipt. Repeated setup checks existing assets instead of silently replacing them. Restore an intentionally changed/broken installation with `./scripts/voice/setup.sh --force-download` after reviewing its source again.

`VOICE_PYTHON=/path/to/python3 ./scripts/voice/setup.sh` selects an interpreter. Setup requires package-index access and initial HTTPS model access. If a trusted wheelhouse already contains the pinned packages **and their compatible transitive dependencies**, install with:

```sh
PIP_NO_INDEX=1 PIP_FIND_LINKS=/absolute/path/to/wheelhouse ./scripts/voice/setup.sh
```

That only replaces the Python package source; the initial voice/model-card download still needs access. After successful setup, generation is offline and needs no network. Direct dependencies are pinned; transitive versions are recorded rather than locked, and relevant runtime versions participate in generation fingerprints. Do not commit environments, models, or receipts. Set optional `expected_model_sha256` / `expected_config_sha256` in the committed configuration to reviewed receipt hashes when a reproducible shared model selection is required.

## Daily commands

Run from the repository root:

```sh
scripts/voice/.venv/bin/python scripts/voice/generate.py --help
scripts/voice/.venv/bin/python scripts/voice/generate.py --list
scripts/voice/.venv/bin/python scripts/voice/generate.py --dry-run --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --id sb-0001
scripts/voice/.venv/bin/python scripts/voice/generate.py --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --all --force
scripts/voice/.venv/bin/python scripts/voice/generate.py --id sb-0001 --speed 90
scripts/voice/.venv/bin/python scripts/voice/generate.py --all --force --speed 90
scripts/voice/.venv/bin/python scripts/voice/generate.py --check --all --speed 90
scripts/voice/.venv/bin/python scripts/voice/generate.py --check --all
```

Repeat `--id` to select several words. Choose exactly one of `--all`, `--id`, or `--list`. `--speed` accepts percentages from 50 through 200 and defaults to 100; for example, 90 is 10% slower than the default and 95 is 5% slower. Piper's length scale is adjusted inversely, and the speed is included in the settings fingerprint. Try one clip and listen before the full batch. Then use `--all --force --speed 90` to regenerate all synthesized clips at 90%; unchanged explicit manual recordings remain protected. Run `--check --all --speed 90` afterward using the same rate. `--check` is a read-only release gate: it checks the installed profile, expected fingerprints, successful status, file existence, and output checksums. A nonzero result must be resolved before deployment.

All content, model, and output paths resolve from the repository, not the current directory. Use absolute script paths from elsewhere, or:

```sh
cd scripts/voice
source .venv/bin/activate
python generate.py --dry-run --all
python generate.py --id sb-0001
```

`--list` and `--dry-run` need **PyYAML**, but not Piper, a downloaded model, or FFmpeg. Dry-run reports missing generation prerequisites and an unverified regeneration plan without loading the voice, writing a manifest, or creating output directories. Install dependencies before expecting these commands to parse the real bank. `--help` needs only Python.

Exit codes: `0` completed/listed/planned or check passed; `1` selected generation failed or check found missing/stale recordings; `2` invalid input, metadata, or prerequisites; `130` interrupted. Some generation prerequisite failures return `2` after recording selected failures. Diagnostics identify the word ID and clip key. Failed replacements retain old bytes but do not advertise them as successful.

## Voice selection and source review

The configurable default is **`en_GB-cori-high`**, a British English female voice selected by the user. Its [model card](https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_GB/cori/high/MODEL_CARD) identifies one speaker, 22,050 Hz audio, and a LibriVox dataset listed as public domain. [LibriVox's public-domain guidance](https://librivox.org/pages/public-domain/) explains that its public-domain status is US-based and may differ elsewhere. These source statements are not a blanket legal conclusion about the model or its generated outputs. Preview the voice at [Piper Voice Samples](https://rhasspy.github.io/piper-samples/) before reviewing the actual spelling recordings.

[Piper 1.8.0](https://pypi.org/project/piper-tts/1.8.0/) is GPL-3.0-or-later software; [PyYAML](https://pypi.org/project/PyYAML/6.0.3/) is MIT-licensed. Tooling licenses, voice-model conditions, dataset conditions, and rights in source texts/manual recordings are separate considerations. Review the saved card and linked terms before distributing recordings; do not assume all Piper voices share the same permissions. Keep source references; recommended credit for this set includes Piper, Cori, and LibriVox. No ONNX model is included in the website, and this documentation does not assign a new license to the site or recordings.

To switch voices, copy `config.json` to another JSON file under `scripts/voice/`, choose a supported voice (including British English if desired), and update **all** `voice.id`, model-card URL, dataset-license URL/description, optional checksum pins, and any required speaker settings. Verify that exact voice's sources and permissions rather than copying the US voice's license fields. For example, after creating `scripts/voice/config-british.json`:

```sh
./scripts/voice/setup.sh --config scripts/voice/config-british.json
scripts/voice/.venv/bin/python scripts/voice/generate.py --config scripts/voice/config-british.json --dry-run --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --config scripts/voice/config-british.json --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --config scripts/voice/config-british.json --check --all
```

Configuration paths are repository-relative (or absolute), even from another working directory. A selected-ID run after a voice/settings change invalidates other generated entries with the old profile; complete the full bank and check it before release. Manual recordings intentionally remain independent of a synthesized voice change.

## Content, caching, and publication

The generator safely parses the entire active vocabulary before selecting IDs. See the [content contract](../../docs/spelling-content.md). It rejects duplicate IDs/keys, malformed fields, unsafe paths, unsupported clip mappings, and escaping symlinks. Each word produces `word.mp3` plus one recording per stable definition, sentence, part-of-speech, and legacy origin ID; referenced origin language labels use the shared recordings described below. The fully reviewed 249-word bank plans **1337 clips**: 996 existing, 319 additional word clues, and 22 shared language labels. Unsupported origins are not invented.

`pronunciation_text` changes the word clip only. Clues retain their own exact normalized text. Source normalization strips outer whitespace and collapses internal ASCII spaces/tabs/newlines without removing punctuation or accents. Stable clue IDs avoid regeneration when entries are reordered.

Fingerprints include spoken text, word/clip identity, model/config/card hashes, Piper and relevant runtime versions, synthesis settings, encoder settings, and FFmpeg/ffprobe versions. Cache hits require matching metadata and output SHA-256, not modification times. One Piper model is loaded lazily per batch. Output is encoded as mono 64 kbps MP3 by default, preserving the synthesis sample rate where compatible, then probed before atomic publication. Unique temporary WAV/MP3 files are cleaned up. The manifest is atomically replaced after each status change. A shared local lock refuses concurrent setup/generation writers.

Selected-ID runs preserve unrelated entries but reconcile stale text/profile/file checksums across the bank. No command automatically deletes old audio. Removed content may leave unreferenced files; cleanup is deliberately manual. Hugo verifies its public manifest contract and bytes, but cannot infer a changed local synthesis configuration: run `--check --all` before building.

## Shared language recordings

Origin language names are referenced through `origin_languages` in word frontmatter and resolved from `data/spelling_origin_languages.json`. See the [authoring contract](../../docs/spelling-content.md#shared-languages-of-origin). Each referenced ID produces one shared clip, e.g. `audio/spelling/shared/origins/french.mp3`, with manifest identity `clips.shared["origins/french"]`. Every word referencing French reuses that recording. Multiple languages are separate clips, never a separate synthesized combination for each word.

`origin_explanation` and `origin_sources` are text/provenance only and **never become synthesis inputs**. Their edits do not regenerate audio. Shared clip fingerprints depend on the canonical label and normal voice/encoder profile, not on how many words reference it. Adding another reference reuses the clip. Altering the catalog label regenerates only that shared clip. Legacy word-specific `origins` remain supported; do not mix the two origin forms on one word.

Single-word generation and validation automatically include its referenced shared clips. `--all` discovers all used labels and generates each once. Shared catalog entries without any active word references are not synthesized. The reserved manifest ID `shared` accepts `origins/<language-id>` keys only. Existing generated/manual word-clue paths and fingerprints are unchanged; manual per-word overrides cannot silently replace a label used by other words.

For the complete enrichment, a dry-run plans **341 new clips** (53 definitions, 249 examples, 17 part-of-speech clues and 22 language names), while the user's original **996 clips skip unchanged**. The first-ten pilot accounts for 23 of these; the remaining-word review adds 318. Any enrichment clips generated later will also skip when unchanged:

```sh
scripts/voice/.venv/bin/python scripts/voice/generate.py --dry-run --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --all
scripts/voice/.venv/bin/python scripts/voice/generate.py --check --all
```

Do not use `--force` unless you intentionally want to regenerate existing synthesized recordings. Explanation playback is not needed or generated. Review the new language names and examples after incremental synthesis; no new production recordings were generated as part of the content/schema edit.

## Manual pronunciation overrides

For an unsuitable pronunciation, first try the optional word-only `pronunciation_text`, regenerate that ID, and listen again. For full control, record a reviewed **mono MP3** under `scripts/voice/manual/`, then map its stable key in the word frontmatter:

```yaml
manual_audio:
  word: scripts/voice/manual/sb-0001/word.mp3
  "sentences/primary": scripts/voice/manual/sb-0001/sentences-primary.mp3
```

Commit these source recordings if appropriate for their permissions. Unlike `static/`, this source directory is not published by Hugo. Sources must resolve inside the repository and have an `.mp3` extension. The generator probes and copies them unchanged to the normal opaque-ID destinations, records manual provenance/source checksums, and preserves their priority even with `--force`. Source edits trigger reimport. Remove the explicit mapping to deliberately restore TTS. Direct edits to generated output without a mapping are not protected and may be regenerated. The editor is responsible for ensuring manually spoken content matches the transcript and for any required recording attribution.

## Review and release

Start with one word and listen to its pronunciation and every clue type before generating the full bank:

```sh
ffplay -nodisp -autoexit static/audio/spelling/sb-0001/word.mp3
ffplay -nodisp -autoexit static/audio/spelling/sb-0001/definitions/primary.mp3
ffplay -nodisp -autoexit static/audio/spelling/sb-0001/sentences/primary.mp3
ffplay -nodisp -autoexit static/audio/spelling/sb-0001/parts-of-speech/primary.mp3
ffprobe -v error -show_streams -show_format static/audio/spelling/sb-0001/word.mp3
```

Use another player if ffplay is unavailable. Check pronunciation, complete words, sentence sense, volume, silence, codec, one channel, sample rate, and positive duration. Replay an unchanged run to verify skips, then edit one clue to verify selective regeneration. No actual speech listening review has been performed in the current environment.

Release order: edit records → dry-run → generate one sample → listen/correct → generate the bank → review recordings → `--check --all` → `hugo` → publish `public/`. Include reviewed MP3s and the manifest in Git. The site remains buildable without audio; it truthfully disables unrecorded word selection rather than using browser TTS or fake recordings.

If setup reports DNS or package-index failures, restore access (or supply a compatible wheelhouse), rerun `./scripts/voice/setup.sh`, then run the tests and sample commands above. If assets/checksums mismatch, review the cause before an explicit `--force-download`. Missing FFmpeg/ffprobe means installing the system package. Bad metadata must be fixed in Markdown; failed MP3 publication can be retried without deleting old files.

## Tests and file map

```sh
python3 -m unittest discover -s scripts/voice/tests -v
scripts/voice/.venv/bin/python -m unittest discover -s scripts/voice/tests -v
bash -n scripts/voice/setup.sh
```

System Python runs dependency-free unit tests using JSON-subset frontmatter fixtures and mocked synthesis; real PyYAML tests skip when unavailable. The FFmpeg test uses synthetic PCM, not Piper speech. Run the virtualenv suite after setup to include safe YAML parsing and the actual 249-word bank. Bootstrap tests use fake download/API modules and verify receipt reuse, changed assets, failed downloads, checksum pins, and license-reference changes.

| File | Responsibility |
| --- | --- |
| `setup.sh`, `requirements.txt` | Prerequisites, environment, pinned direct packages |
| `config.json` | Configurable voice, paths, synthesis and MP3 settings |
| `bootstrap.py` | Supported downloader, installed API check, card/checksum receipt |
| `common.py` | Safe metadata, containment, fingerprints, lock and atomic JSON |
| `generate.py` | CLI, incremental synthesis/manual import, probing and manifest |
| `tests/test_voice.py` | Isolated tooling and encoder tests |
| `.gitignore` | Local environments/models/cache, never publishable MP3s |
