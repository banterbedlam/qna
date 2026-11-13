import contextlib
from dataclasses import dataclass
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit


REPOSITORY = Path(__file__).resolve().parents[2]
WORD_ID = re.compile(r"sb-[0-9]{4,}\Z")
CLUE_ID = re.compile(r"[a-z][a-z0-9-]*\Z")
VOICE_ID = re.compile(r"[a-z]{2,3}_[A-Z]{2}-[A-Za-z0-9_]+-(?:x_low|low|medium|high)\Z")
CLIP_KEY = re.compile(r"(?:word|(?:definitions|sentences|parts-of-speech|origins)/[a-z][a-z0-9-]*)\Z")
FIELDS = ("definitions", "sentences", "parts_of_speech", "origins")


class VoiceError(Exception):
    pass


def normalized(text):
    return re.sub(r"[\t\r\n ]+", " ", text.strip())


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def file_hash(path):
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def contained(root, path):
    root = root.resolve()
    result = path.resolve()
    if not result.is_relative_to(root):
        raise VoiceError(f"Path must stay inside {root}: {path}")
    return result


def repo_path(root, value):
    if not isinstance(value, str) or not value.strip() or Path(value).is_absolute() or "\\" in value:
        raise VoiceError(f"Expected a relative repository path: {value!r}")
    return contained(root, root / value)


def load_config(path=None, root=REPOSITORY):
    path = Path(path) if path else root / "scripts/voice/config.json"
    if not path.is_absolute():
        path = root / path
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or any(not isinstance(config.get(section), dict) for section in ("voice", "paths", "synthesis", "encoder", "runtime")):
            raise VoiceError("Configuration sections must be JSON objects: voice, paths, synthesis, encoder, runtime")
        voice, paths = config["voice"], config["paths"]
        if not isinstance(voice["id"], str) or not VOICE_ID.fullmatch(voice["id"]):
            raise VoiceError("Invalid configurable Piper voice ID")
        for field in ("model_card_url", "dataset_license_url", "dataset_license"):
            if not isinstance(voice[field], str) or not voice[field].strip():
                raise VoiceError(f"voice.{field} must be a nonempty string")
        if not all(voice[field].startswith("https://") for field in ("model_card_url", "dataset_license_url")):
            raise VoiceError("Voice documentation URLs must use HTTPS")
        for field in ("expected_model_sha256", "expected_config_sha256"):
            value = voice.get(field)
            if value is not None and (not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value)):
                raise VoiceError(f"Invalid voice.{field}")
        for field in ("content", "output", "manifest"):
            repo_path(root, paths[field])
        if paths["output"] != "static/audio/spelling" or paths["manifest"] != "data/spelling_audio.json":
            raise VoiceError("Keep output/manifest paths aligned with the Hugo audio contract")
        contained(root / "scripts/voice", repo_path(root, voice["model_dir"]))
        encoder = config["encoder"]
        if encoder["codec"] != "libmp3lame" or type(encoder["channels"]) is not int or encoder["channels"] != 1:
            raise VoiceError("Audio must use libmp3lame and one channel")
        if type(encoder["bitrate_kbps"]) is not int or not 8 <= encoder["bitrate_kbps"] <= 320:
            raise VoiceError("bitrate_kbps must be an integer from 8 to 320")
        synthesis = config["synthesis"]
        if set(synthesis) - {"speaker_id", "length_scale", "noise_scale", "noise_w_scale", "normalize_audio", "volume"}:
            raise VoiceError("Unknown Piper synthesis setting")
        for field in ("length_scale", "noise_scale", "noise_w_scale", "volume"):
            value = synthesis[field]
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (field in ("length_scale", "volume") and value == 0):
                raise VoiceError(f"Invalid synthesis.{field}")
        if type(synthesis["normalize_audio"]) is not bool:
            raise VoiceError("normalize_audio must be boolean")
        speaker = synthesis["speaker_id"]
        if speaker is not None and (type(speaker) is not int or speaker < 0):
            raise VoiceError("speaker_id must be null or a nonnegative integer")
        for field in ("piper_version", "ffmpeg", "ffprobe"):
            if not isinstance(config["runtime"][field], str) or not config["runtime"][field].strip():
                raise VoiceError(f"Invalid runtime.{field}")
        return config
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise VoiceError(f"Cannot read configuration {path}: {error}") from error


def load_yaml(text):
    try:
        import yaml
    except ImportError as error:
        raise VoiceError("PyYAML is missing. Run scripts/voice/setup.sh or install scripts/voice/requirements.txt in its virtual environment.") from error

    class UniqueLoader(yaml.SafeLoader):
        pass

    def mapping(loader, node, deep=False):
        loader.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise VoiceError(f"Duplicate or non-string YAML key: {key!r}")
            result[key] = loader.construct_object(value_node, deep=deep)
        return result

    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    try:
        return yaml.load(text, Loader=UniqueLoader)
    except yaml.YAMLError as error:
        raise VoiceError(f"Invalid YAML: {error}") from error


def frontmatter(path):
    try:
        text = path.read_text(encoding="utf-8-sig")
        match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, re.DOTALL)
        if not match:
            raise VoiceError("YAML frontmatter is required")
        result = load_yaml(match[1])
        if not isinstance(result, dict):
            raise VoiceError("Frontmatter must be a map")
        return result
    except (OSError, UnicodeError, VoiceError) as error:
        raise VoiceError(f"{path}: {error}") from error


@dataclass(frozen=True)
class Clip:
    word_id: str
    key: str
    text: str
    manual_source: Path | None = None
    word_ids: tuple[str, ...] = ()

    @property
    def url(self):
        return f"audio/spelling/{self.word_id}/{self.key}.mp3"

    def output(self, root):
        return contained(root / "static/audio/spelling", root / "static" / self.url)


def origin_languages(root):
    path = repo_path(root, "data/spelling_origin_languages.json")
    if not path.exists():
        return {}
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(catalog, dict):
            raise VoiceError("Origin language catalog must be a map")
        for identity, entry in catalog.items():
            if not CLUE_ID.fullmatch(identity) or not isinstance(entry, dict) or not isinstance(entry.get("text"), str) or not normalized(entry["text"]):
                raise VoiceError(f"Invalid origin language catalog entry: {identity!r}")
        return catalog
    except (OSError, ValueError) as error:
        raise VoiceError(f"Cannot read origin language catalog: {error}") from error


def word_origins(metadata, catalog, path):
    references = metadata.get("origin_languages", [])
    if not isinstance(references, list) or any(not isinstance(identity, str) or identity not in catalog for identity in references):
        raise VoiceError(f"{path}: origin_languages must list known catalog IDs")
    if len(set(references)) != len(references):
        raise VoiceError(f"{path}: duplicate origin language")
    if "origin_languages" in metadata and "origins" in metadata:
        raise VoiceError(f"{path}: do not combine origins and origin_languages")
    if "origin_explanation" in metadata and (not isinstance(metadata["origin_explanation"], str) or not metadata["origin_explanation"].strip()):
        raise VoiceError(f"{path}: origin_explanation must be a nonempty string")
    sources = metadata.get("origin_sources", [])
    if not isinstance(sources, list) or any(not isinstance(source, str) or not source.startswith("https://") or not urlsplit(source).netloc or any(character.isspace() for character in source) for source in sources):
        raise VoiceError(f"{path}: origin_sources must list HTTPS URLs")
    if (references or "origin_explanation" in metadata) and not sources:
        raise VoiceError(f"{path}: sourced origin information needs origin_sources")
    return references


def discover(root, config):
    directory = repo_path(root, config["paths"]["content"])
    if not directory.is_dir():
        raise VoiceError(f"Word content directory is missing: {directory}")
    pages = {}
    for path in sorted(directory.rglob("*.md")):
        contained(directory, path)
        pages[path] = frontmatter(path)
    parts = {}
    part_ids = set()
    for path, metadata in pages.items():
        if metadata.get("spelling_part") is True:
            identity = metadata.get("part_id")
            if path.name != "_index.md" or not isinstance(identity, str) or not re.fullmatch(r"part-[0-9]{2,}", identity):
                raise VoiceError(f"{path}: invalid part_id or part page")
            if identity in part_ids:
                raise VoiceError(f"{path}: duplicate part_id {identity!r}")
            part_ids.add(identity)
            parts[path.parent] = metadata
    words = {}
    clips = []
    catalog = origin_languages(root)
    shared = {}
    for path, metadata in pages.items():
        if path.name == "_index.md":
            continue
        if metadata.get("type") != "spelling-word":
            raise VoiceError(f"{path}: type must be spelling-word")
        if type(metadata.get("build", {})) is not dict:
            raise VoiceError(f"{path}: build must be a map")
        if metadata.get("draft") is True or metadata.get("build", {}).get("list") == "never":
            continue
        ancestors = [part for part in parts if path.is_relative_to(part)]
        if len(ancestors) != 1:
            raise VoiceError(f"{path}: word must belong to exactly one part")
        parent = parts[ancestors[0]]
        if not isinstance(parent.get("build", {}), dict):
            raise VoiceError(f"{ancestors[0]}: part build options must be a map")
        if parent.get("draft") is True or parent.get("build", {}).get("list") == "never":
            continue
        for field in ("id", "title", "word"):
            if not isinstance(metadata.get(field), str) or not metadata[field].strip():
                raise VoiceError(f"{path}: {field} must be a nonempty string")
        identity = metadata["id"]
        if not WORD_ID.fullmatch(identity):
            raise VoiceError(f"{path}: invalid word ID {identity!r}")
        if identity in words:
            raise VoiceError(f"{path}: duplicate word ID {identity!r}")
        if "difficulty" in metadata and (type(metadata["difficulty"]) not in (int, float) or metadata["difficulty"] not in (1, 2, 3)):
            raise VoiceError(f"{path}: difficulty must be an integer from 1 to 3")
        spoken = metadata.get("pronunciation_text", metadata["word"])
        if not isinstance(spoken, str) or not spoken.strip():
            raise VoiceError(f"{path}: pronunciation_text must be a nonempty string")
        for language in word_origins(metadata, catalog, path):
            shared.setdefault(language, set()).add(identity)
        planned = {"word": spoken}
        for field in FIELDS:
            entries = metadata.get(field, [] if field == "origins" else None)
            if not isinstance(entries, list) or (field != "origins" and not entries):
                raise VoiceError(f"{path}: {field} must be a {'nonempty ' if field != 'origins' else ''}list")
            seen = set()
            for entry in entries:
                if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not CLUE_ID.fullmatch(entry["id"]):
                    raise VoiceError(f"{path}: invalid {field} clue ID")
                if entry["id"] in seen:
                    raise VoiceError(f"{path}: duplicate {field} clue ID")
                seen.add(entry["id"])
                text = entry.get("text")
                if not isinstance(text, str) or not text.strip():
                    raise VoiceError(f"{path}: {field} text must be nonempty")
                sentence = re.sub(r" +", " ", "".join(character if character.isalnum() or character in "'’-" else " " for character in text.lower()))
                if field == "sentences" and f" {metadata['word'].strip().lower()} " not in f" {sentence} ":
                    raise VoiceError(f"{path}: sentence must contain the complete target word")
                planned[f"{field.replace('_', '-')}/{entry['id']}"] = text
        manual = metadata.get("manual_audio", {})
        if not isinstance(manual, dict) or set(manual) - planned.keys():
            raise VoiceError(f"{path}: manual_audio must map existing clip keys to repository MP3 paths")
        for key, text in planned.items():
            source = repo_path(root, manual[key]) if key in manual else None
            if source is not None and source.suffix.lower() != ".mp3":
                raise VoiceError(f"{path}: manual_audio requires MP3 source files")
            clip = Clip(identity, key, normalized(text), source)
            clip.output(root)
            clips.append(clip)
        words[identity] = metadata["word"].strip()
    for language, references in shared.items():
        clip = Clip("shared", f"origins/{language}", normalized(catalog[language]["text"]), word_ids=tuple(sorted(references)))
        clip.output(root)
        clips.append(clip)
    return words, sorted(clips, key=lambda clip: (clip.word_id, clip.key))


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=".voice-", suffix=".json", delete=False) as output:
            temporary = Path(output.name)
            json.dump(data, output, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


@contextlib.contextmanager
def generation_lock(root):
    path = repo_path(root, "scripts/voice/.cache/generate.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise VoiceError("Another voice setup/generation process is running; retry after it finishes") from error
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
