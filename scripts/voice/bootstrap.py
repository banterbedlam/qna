import argparse
import importlib.metadata
import inspect
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
from urllib.request import urlopen

sys.dont_write_bytecode = True

from common import REPOSITORY, VoiceError, atomic_json, contained, file_hash, generation_lock, load_config, repo_path


def install(config, root, force=False):
    expected_version = config["runtime"]["piper_version"]
    actual_version = importlib.metadata.version("piper-tts")
    if actual_version != expected_version:
        raise VoiceError(f"Expected piper-tts {expected_version}, found {actual_version}")
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    from piper.download_voices import download_voice

    if "syn_config" not in inspect.signature(PiperVoice.synthesize_wav).parameters or "config_path" not in inspect.signature(PiperVoice.load).parameters:
        raise VoiceError("Installed Piper API does not match the documented load/synthesize_wav integration")
    SynthesisConfig(**config["synthesis"])
    identity = config["voice"]["id"]
    directory = repo_path(root, config["voice"]["model_dir"])
    receipt_path = directory / f"{identity}.assets.json"
    names = {"model_sha256": f"{identity}.onnx", "model_config_sha256": f"{identity}.onnx.json", "model_card_sha256": f"{identity}.MODEL_CARD"}
    for filename in (*names.values(), receipt_path.name):
        contained(directory, directory / filename)
    with generation_lock(root):
        if receipt_path.exists() and not force:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            if not isinstance(receipt, dict) or type(receipt.get("schema_version")) is not int or receipt["schema_version"] != 1 or receipt.get("model_id") != identity:
                raise VoiceError("Installed voice receipt has the wrong model ID")
            for field in ("model_card_url", "dataset_license_url", "dataset_license"):
                if receipt.get(field) != config["voice"][field]:
                    raise VoiceError(f"Voice documentation changed ({field}); review it and use --force-download")
            for field, filename in names.items():
                path = directory / filename
                if not path.is_file() or file_hash(path) != receipt.get(field):
                    raise VoiceError(f"Installed voice asset missing/changed: {filename}. Use --force-download to restore it")
            for expected, actual in (("expected_model_sha256", "model_sha256"), ("expected_config_sha256", "model_config_sha256")):
                if config["voice"].get(expected) and config["voice"][expected] != receipt[actual]:
                    raise VoiceError(f"Installed voice does not match configured {expected}")
            print(f"Voice {identity} already installed; checksums and Piper {actual_version} API verified.")
            return
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".download-", dir=directory) as temporary:
            staging = Path(temporary)
            socket.setdefaulttimeout(30)
            print(f"Downloading {identity} with Piper's supported downloader…", flush=True)
            download_voice(identity, download_dir=staging)
            card_path = staging / names["model_card_sha256"]
            with urlopen(config["voice"]["model_card_url"], timeout=30) as response:
                card_path.write_bytes(response.read())
            hashes = {field: file_hash(staging / filename) for field, filename in names.items()}
            for expected, actual in (("expected_model_sha256", "model_sha256"), ("expected_config_sha256", "model_config_sha256")):
                if config["voice"].get(expected) and config["voice"][expected] != hashes[actual]:
                    raise VoiceError(f"Downloaded voice does not match configured {expected}; existing assets were preserved")
            model_config = json.loads((staging / names["model_config_sha256"]).read_text(encoding="utf-8"))
            if not (staging / names["model_sha256"]).stat().st_size or int(model_config["audio"]["sample_rate"]) <= 0:
                raise VoiceError("Downloaded model/config is empty or invalid")
            receipt = {"schema_version": 1, "model_id": identity, **hashes,
                       "piper_version": actual_version, "model_card_url": config["voice"]["model_card_url"],
                       "dataset_license_url": config["voice"]["dataset_license_url"],
                       "dataset_license": config["voice"]["dataset_license"]}
            for filename in names.values():
                os.replace(staging / filename, directory / filename)
            atomic_json(receipt_path, receipt)
        print(f"Installed {identity}. Review {directory / names['model_card_sha256']} before distributing recordings.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Install the configured offline voice and save its model card/checksums.")
    parser.add_argument("--config", type=Path, help="Configuration path relative to the repository, or absolute")
    parser.add_argument("--force-download", action="store_true", help="Explicitly replace existing voice assets from the supported download source")
    arguments = parser.parse_args(argv)
    try:
        install(load_config(arguments.config), REPOSITORY, arguments.force_download)
        return 0
    except (Exception, KeyboardInterrupt) as error:
        print(f"Voice setup failed: {error}. Check package/model download access and the selected voice configuration; then rerun setup.sh.", file=sys.stderr)
        return 130 if isinstance(error, KeyboardInterrupt) else 2


if __name__ == "__main__":
    sys.exit(main())
