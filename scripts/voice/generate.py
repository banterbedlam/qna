import argparse
import copy
import importlib.metadata
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

sys.dont_write_bytecode = True

from common import (
    CLIP_KEY, REPOSITORY, WORD_ID, Clip, VoiceError, atomic_json, contained,
    digest, discover, file_hash, generation_lock, load_config, repo_path,
)


def run_command(arguments):
    try:
        return subprocess.run(arguments, check=True, capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.SubprocessError) as error:
        details = getattr(error, "stderr", None) or str(error)
        raise VoiceError(f"{arguments[0]} failed: {details.strip()}") from error


def environment(config, root):
    binaries = {}
    versions = {}
    for name in ("ffmpeg", "ffprobe"):
        binary = shutil.which(config["runtime"][name])
        if not binary:
            raise VoiceError(f"Missing {name}. Install Debian's ffmpeg package and retry")
        binaries[name] = binary
        details = run_command([binary, "-version"]).stdout.splitlines()
        if not details:
            raise VoiceError(f"{name} did not report a version")
        versions[name] = details[0]
    packages = {}
    for name in ("piper-tts", "onnxruntime", "numpy"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as error:
            raise VoiceError(f"Missing {name}. Run scripts/voice/setup.sh and use scripts/voice/.venv/bin/python") from error
    if packages["piper-tts"] != config["runtime"]["piper_version"]:
        raise VoiceError(f"Expected piper-tts {config['runtime']['piper_version']}; found {packages['piper-tts']}. Rerun setup.sh")
    directory = repo_path(root, config["voice"]["model_dir"])
    identity = config["voice"]["id"]
    model = contained(directory, directory / f"{identity}.onnx")
    model_config = contained(directory, directory / f"{identity}.onnx.json")
    card = contained(directory, directory / f"{identity}.MODEL_CARD")
    receipt_path = contained(directory, directory / f"{identity}.assets.json")
    for path in (model, model_config, card, receipt_path):
        if not path.is_file():
            raise VoiceError(f"Missing voice asset {path.name}. Run scripts/voice/setup.sh to install the selected voice")
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        hashes = {"model_sha256": file_hash(model), "model_config_sha256": file_hash(model_config), "model_card_sha256": file_hash(card)}
        if type(receipt.get("schema_version")) is not int or receipt["schema_version"] != 1 or receipt.get("model_id") != identity:
            raise VoiceError("Voice receipt does not match the selected model; rerun setup.sh")
        for name, checksum in hashes.items():
            if receipt.get(name) != checksum:
                raise VoiceError(f"Voice asset checksum changed ({name}); restore it or run setup.sh --force-download")
        for expected, actual in (("expected_model_sha256", "model_sha256"), ("expected_config_sha256", "model_config_sha256")):
            if config["voice"].get(expected) and config["voice"][expected] != hashes[actual]:
                raise VoiceError(f"Configured {expected} does not match the installed model")
    except (OSError, ValueError, AttributeError) as error:
        raise VoiceError(f"Invalid voice installation receipt: {error}") from error
    profile = {
        "format_version": 1, "model_id": identity, **hashes, "packages": packages,
        "synthesis": config["synthesis"], "encoder": config["encoder"], "tools": versions,
    }
    signature = digest(profile)
    public = {"model_id": identity, "model_sha256": hashes["model_sha256"],
              "model_config_sha256": hashes["model_config_sha256"], "piper_version": packages["piper-tts"],
              "settings_fingerprint": signature}
    return {"signature": signature, "public": public, "profile": profile,
            "model": model, "model_config": model_config, **binaries}


def expected_entry(clip, context):
    provenance = "manual" if clip.manual_source else "generated"
    ingredients = {"format_version": 1, "word_id": clip.word_id, "key": clip.key,
                   "source_text": clip.text, "provenance": provenance}
    if clip.manual_source:
        if not clip.manual_source.is_file():
            raise VoiceError(f"Manual recording is missing: {clip.manual_source}")
        ingredients["manual_source_sha256"] = file_hash(clip.manual_source)
    else:
        ingredients["settings_fingerprint"] = context["signature"]
    return {"url": clip.url, "source_text": clip.text, "provenance": provenance,
            "fingerprint": digest(ingredients),
            **({"manual_source_sha256": ingredients["manual_source_sha256"]} if clip.manual_source
               else {"settings_fingerprint": context["signature"]})}


def load_manifest(path):
    if not path.exists():
        return {"schema_version": 1, "clips": {}}
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1 or not isinstance(manifest.get("clips"), dict):
            raise VoiceError("Manifest must have schema_version 1 and a clips map")
        for identity, entries in manifest["clips"].items():
            if (identity != "shared" and not WORD_ID.fullmatch(identity)) or not isinstance(entries, dict):
                raise VoiceError("Invalid manifest word ID or clip map")
            for key, entry in entries.items():
                if not CLIP_KEY.fullmatch(key) or not isinstance(entry, dict):
                    raise VoiceError("Invalid manifest clip key or entry")
                if identity == "shared" and not key.startswith("origins/"):
                    raise VoiceError("Shared manifest entries must be origin language recordings")
        return manifest
    except (OSError, ValueError, TypeError) as error:
        raise VoiceError(f"Cannot read manifest {path}; restore or fix it before generation: {error}") from error


def cache_hit(root, clip, entry, expected):
    try:
        output = clip.output(root)
        return bool(entry and entry.get("status") == "success" and output.is_file()
                    and all(entry.get(key) == value for key, value in expected.items())
                    and entry.get("output_sha256") == file_hash(output))
    except OSError:
        return False


def inspect_audio(path, ffprobe):
    result = run_command([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    try:
        metadata = json.loads(result.stdout)
        streams = metadata["streams"]
        if len(streams) != 1 or streams[0].get("codec_name") != "mp3" or streams[0].get("channels") != 1:
            raise VoiceError("Recording must contain one mono MP3 audio stream")
        duration = float(metadata["format"]["duration"])
        if int(streams[0]["sample_rate"]) <= 0 or not math.isfinite(duration) or duration <= 0:
            raise VoiceError("Recording has no usable sample rate or duration")
        return metadata
    except (KeyError, TypeError, ValueError) as error:
        raise VoiceError(f"Invalid ffprobe metadata for {path}: {error}") from error


class PiperRunner:
    def __init__(self, config, context):
        try:
            from piper import PiperVoice
            from piper.config import SynthesisConfig
        except ImportError as error:
            raise VoiceError("Piper Python API is unavailable; rerun scripts/voice/setup.sh") from error
        self.voice = PiperVoice.load(str(context["model"]), config_path=str(context["model_config"]), use_cuda=False)
        self.settings = SynthesisConfig(**config["synthesis"])

    def synthesize(self, text, output):
        with wave.open(str(output), "wb") as wav:
            self.voice.synthesize_wav(text, wav, syn_config=self.settings)


def publish_clip(root, clip, config, context, runner):
    output = clip.output(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".voice-", dir=output.parent) as directory:
        temporary = Path(directory)
        mp3 = temporary / "clip.mp3"
        if clip.manual_source:
            inspect_audio(clip.manual_source, context["ffprobe"])
            shutil.copyfile(clip.manual_source, mp3)
        else:
            wav = temporary / "clip.wav"
            runner.synthesize(clip.text, wav)
            run_command([context["ffmpeg"], "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                         "-i", str(wav), "-vn", "-ac", "1", "-codec:a", config["encoder"]["codec"],
                         "-b:a", f"{config['encoder']['bitrate_kbps']}k", "-map_metadata", "-1", str(mp3)])
        inspect_audio(mp3, context["ffprobe"])
        checksum = file_hash(mp3)
        os.replace(mp3, output)
    return checksum


def reconcile(root, manifest, expected, errors):
    changed = 0
    for identity, entries in manifest["clips"].items():
        for key, entry in entries.items():
            if entry.get("status") != "success":
                continue
            clip = Clip(identity, key, entry.get("source_text", ""))
            output = clip.output(root)
            reason = None
            try:
                if entry.get("url") != clip.url or not output.is_file() or entry.get("output_sha256") != file_hash(output):
                    reason = "Output is missing, replaced, or has an invalid path/checksum"
            except OSError as error:
                reason = f"Output cannot be verified: {error}"
            if not reason and (identity, key) in errors:
                reason = errors[identity, key]
            elif not reason and (identity, key) in expected and any(entry.get(field) != value for field, value in expected[identity, key].items()):
                reason = "Content, voice settings, encoder, or manual source changed"
            if reason:
                entry.update(status="stale", error=reason)
                changed += 1
    return changed


def generate(root, config, all_clips, selected, context_factory=environment, runner_factory=PiperRunner):
    manifest_path = repo_path(root, config["paths"]["manifest"])
    with generation_lock(root):
        manifest = load_manifest(manifest_path)
        try:
            context = context_factory(config, root)
        except VoiceError as error:
            reconcile(root, manifest, {}, {})
            for clip in selected:
                manifest["clips"].setdefault(clip.word_id, {})[clip.key] = {
                    "status": "failed", "url": clip.url, "source_text": clip.text,
                    "provenance": "manual" if clip.manual_source else "generated", "error": str(error),
                }
                print(f"FAILED {clip.word_id} {clip.key}: {error}", file=sys.stderr)
            atomic_json(manifest_path, manifest)
            print(f"Summary: 0 generated/imported, 0 skipped, {len(selected)} failed; generation prerequisites are unavailable.")
            raise
        expected, errors = {}, {}
        for clip in all_clips:
            try:
                expected[clip.word_id, clip.key] = expected_entry(clip, context)
            except (OSError, VoiceError) as error:
                errors[clip.word_id, clip.key] = str(error)
        stale = reconcile(root, manifest, expected, errors)
        manifest["voice"] = context["public"]
        atomic_json(manifest_path, manifest)
        counts = {"generated": 0, "skipped": 0, "failed": 0}
        runner = None
        runner_error = None
        for clip in selected:
            entries = manifest["clips"].setdefault(clip.word_id, {})
            entry = entries.get(clip.key)
            desired = expected.get((clip.word_id, clip.key))
            if desired and cache_hit(root, clip, entry, desired) and (not config.get("force") or clip.manual_source):
                counts["skipped"] += 1
                print(f"SKIP {clip.word_id} {clip.key}")
                continue
            entries[clip.key] = {**(desired or {"url": clip.url, "source_text": clip.text}), "status": "pending"}
            atomic_json(manifest_path, manifest)
            try:
                if desired is None:
                    raise VoiceError(errors[clip.word_id, clip.key])
                if not clip.manual_source and runner is None:
                    if runner_error:
                        raise VoiceError(runner_error)
                    try:
                        runner = runner_factory(config, context)
                    except Exception as error:
                        runner_error = f"Cannot load Piper model: {error}"
                        raise VoiceError(runner_error) from error
                checksum = publish_clip(root, clip, config, context, runner)
                entries[clip.key] = {**desired, "status": "success", "output_sha256": checksum}
                counts["generated"] += 1
                print(f"OK {clip.word_id} {clip.key}")
            except Exception as error:
                entries[clip.key].update(status="failed", error=str(error))
                counts["failed"] += 1
                print(f"FAILED {clip.word_id} {clip.key}: {error}", file=sys.stderr)
            finally:
                atomic_json(manifest_path, manifest)
        print(f"Summary: {counts['generated']} generated/imported, {counts['skipped']} skipped, {counts['failed']} failed; {stale} old entries invalidated.")
        return 1 if counts["failed"] else 0


def parser():
    result = argparse.ArgumentParser(description="Generate offline Piper spelling MP3s and Hugo availability metadata.")
    selection = result.add_mutually_exclusive_group(required=True)
    selection.add_argument("--all", action="store_true", help="Select every published word in all parts")
    selection.add_argument("--id", action="append", metavar="STABLE_ID", help="Select one word; repeat for more IDs")
    selection.add_argument("--list", action="store_true", help="List word IDs without loading audio tools")
    mode = result.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Show planned actions without writing files or loading Piper")
    mode.add_argument("--check", action="store_true", help="Verify selected fingerprints/files without generating or writing")
    result.add_argument("--force", action="store_true", help="Regenerate synthesized clips; unchanged manual recordings remain protected")
    result.add_argument("--speed", type=speed_percentage, default=100.0, metavar="PERCENT",
                        help="Speech rate percentage from 50 to 200 (default: 100)")
    result.add_argument("--config", type=Path, help="Configuration path; relative paths resolve from the repository")
    return result


def speed_percentage(value):
    try:
        percentage = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("speed must be a percentage from 50 to 200") from error
    if not math.isfinite(percentage) or not 50 <= percentage <= 200:
        raise argparse.ArgumentTypeError("speed must be a percentage from 50 to 200")
    return percentage


def main(argv=None, root=REPOSITORY):
    arguments = parser().parse_args(argv)
    if arguments.list and (arguments.dry_run or arguments.check or arguments.force or arguments.speed != 100):
        parser().error("--list cannot be combined with generation modes")
    if arguments.check and arguments.force:
        parser().error("--check cannot be combined with --force")
    try:
        config = load_config(arguments.config, root)
        words, clips = discover(root, config)
        if arguments.id:
            missing = set(arguments.id) - words.keys()
            if missing:
                raise VoiceError("Unknown word ID(s): " + ", ".join(sorted(missing)))
        if arguments.list:
            for identity in sorted(words):
                print(identity + "\t" + json.dumps(words[identity], ensure_ascii=False))
            return 0
        selected = [clip for clip in clips if arguments.all or clip.word_id in arguments.id or any(identity in arguments.id for identity in clip.word_ids)]
        if not selected:
            raise VoiceError("No words selected; check the word bank and IDs")
        config = copy.deepcopy(config)
        config["synthesis"]["length_scale"] *= 100 / arguments.speed
        config["force"] = arguments.force
        if arguments.dry_run or arguments.check:
            manifest = load_manifest(repo_path(root, config["paths"]["manifest"]))
            context = None
            try:
                context = environment(config, root)
            except VoiceError as error:
                if arguments.check:
                    raise
                print(f"Generation prerequisites unavailable: {error}", file=sys.stderr)
            failures = 0
            for clip in selected:
                entry = manifest["clips"].get(clip.word_id, {}).get(clip.key)
                try:
                    desired = expected_entry(clip, context) if context or clip.manual_source else None
                    unchanged = bool(desired and cache_hit(root, clip, entry, desired))
                    action = "SKIP" if unchanged and (not arguments.force or clip.manual_source) else "GENERATE"
                    if arguments.check and not unchanged:
                        failures += 1
                        action = "STALE/MISSING"
                    print(f"{action} {clip.word_id} {clip.key}")
                except (OSError, VoiceError) as error:
                    failures += 1
                    print(f"FAILED {clip.word_id} {clip.key}: {error}", file=sys.stderr)
            print(f"{'Check' if arguments.check else 'Dry run'}: {len(selected)} clips; {failures} failures; no files written.")
            return 1 if failures else 0
        return generate(root, config, clips, selected)
    except (VoiceError, OSError, ValueError) as error:
        print(f"Voice generation error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Interrupted; unfinished clips are not marked successful.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
