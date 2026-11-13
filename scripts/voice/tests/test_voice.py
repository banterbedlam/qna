import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import wave


VOICE_DIRECTORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VOICE_DIRECTORY))
import common
import generate
import bootstrap


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="qna-voice-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = json.loads((VOICE_DIRECTORY / "config.json").read_text())
        config_path = self.root / "scripts/voice/config.json"
        config_path.parent.mkdir(parents=True)
        config_path.write_text(json.dumps(self.config))
        self.metadata = {
            "title": "queue", "type": "spelling-word", "id": "sb-0001", "word": "queue",
            "definitions": [{"id": "primary", "text": 'A line at the café\'s "entry".'}],
            "sentences": [{"id": "primary", "text": "We joined the queue."}],
            "parts_of_speech": [{"id": "primary", "text": "noun"}],
        }
        self.write_page("part-01/_index.md", {"spelling_part": True, "part_id": "part-01"})
        self.write_page("part-01/words/queue.md", self.metadata)
        self.yaml = mock.patch.object(common, "load_yaml", side_effect=json.loads)
        self.yaml.start()
        self.addCleanup(self.yaml.stop)
        self.output = io.StringIO()
        self.stdout = contextlib.redirect_stdout(self.output)
        self.stderr = contextlib.redirect_stderr(self.output)
        self.stdout.__enter__()
        self.stderr.__enter__()
        self.addCleanup(self.stdout.__exit__, None, None, None)
        self.addCleanup(self.stderr.__exit__, None, None, None)
        self.context = {"signature": "a" * 64, "public": {"model_id": "fixture", "settings_fingerprint": "a" * 64},
                        "ffmpeg": shutil.which("ffmpeg") or "ffmpeg", "ffprobe": shutil.which("ffprobe") or "ffprobe"}
        self.runner_loads = 0
        self.published = []

    def write_page(self, filename, metadata):
        path = self.root / "content/spelling" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\n" + json.dumps(metadata, ensure_ascii=False) + "\n---\nBody text.\n")
        return path

    def clips(self):
        return common.discover(self.root, self.config)[1]

    def runner(self, config, context):
        self.runner_loads += 1
        return SimpleNamespace()

    def publish(self, root, clip, config, context, runner):
        self.published.append((clip.word_id, clip.key))
        path = clip.output(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(clip.manual_source.read_bytes() if clip.manual_source else b"mock MP3 " + clip.text.encode())
        return common.file_hash(path)

    def run_generation(self, selected=None):
        clips = self.clips()
        with mock.patch.object(generate, "publish_clip", side_effect=self.publish):
            return generate.generate(self.root, self.config, clips, clips if selected is None else selected,
                                     context_factory=lambda config, root: self.context, runner_factory=self.runner)

    def manifest(self):
        return json.loads((self.root / "data/spelling_audio.json").read_text())

    def test_frontmatter_utf8_quotes_and_crlf(self):
        path = self.write_page("part-01/words/queue.md", self.metadata)
        text = path.read_text().replace("\n", "\r\n")
        path.write_bytes(text.encode())
        self.assertEqual(common.frontmatter(path), self.metadata)
        self.assertEqual(len(self.clips()), 4)

    def test_missing_frontmatter_or_nonmap_fails(self):
        path = self.root / "content/spelling/bad.md"
        for text in ("no frontmatter", "---\n[]\n---\n"):
            path.write_text(text)
            with self.assertRaises(common.VoiceError):
                common.frontmatter(path)

    def test_duplicate_ids_are_detected_outside_selected_word(self):
        self.write_page("part-01/words/nested/other.md", self.metadata)
        with self.assertRaisesRegex(common.VoiceError, "duplicate word ID"):
            self.clips()
        self.assertEqual(generate.main(["--id", "sb-0001", "--dry-run"], self.root), 2)

    def test_required_fields_and_sentence_validation(self):
        for field in ("id", "title", "word", "definitions", "sentences", "parts_of_speech"):
            metadata = copy.deepcopy(self.metadata)
            del metadata[field]
            self.write_page("part-01/words/queue.md", metadata)
            with self.subTest(field=field), self.assertRaises(common.VoiceError):
                self.clips()
        metadata = dict(self.metadata, sentences=[{"id": "primary", "text": "We were queueing."}])
        self.write_page("part-01/words/queue.md", metadata)
        with self.assertRaisesRegex(common.VoiceError, "complete target"):
            self.clips()

    def test_duplicate_clues_and_optional_field_types(self):
        for change in ({"definitions": self.metadata["definitions"] * 2}, {"difficulty": True},
                       {"difficulty": 1.5}, {"pronunciation_text": " "}, {"manual_audio": []},
                       {"origins": "Latin"}, {"definitions": [{"id": "../bad", "text": "Text"}]}):
            with self.subTest(change=change):
                self.write_page("part-01/words/queue.md", dict(self.metadata, **change))
                with self.assertRaises(common.VoiceError):
                    self.clips()

    def test_nested_words_and_drafts(self):
        self.write_page("part-01/words/nested/other.md", dict(self.metadata, id="sb-0002"))
        self.write_page("part-01/words/draft.md", dict(self.metadata, id="sb-0003", draft=True))
        self.assertEqual(len(self.clips()), 8)

    def test_unsafe_paths_ids_manual_keys_and_symlinks(self):
        for change in ({"id": "../../escape"}, {"manual_audio": {"word": "../escape.mp3"}},
                       {"manual_audio": {"unknown": "manual.mp3"}}):
            self.write_page("part-01/words/queue.md", dict(self.metadata, **change))
            with self.assertRaises(common.VoiceError):
                self.clips()
        self.write_page("part-01/words/queue.md", self.metadata)
        with tempfile.TemporaryDirectory() as outside:
            target = self.root / "static/audio/spelling/sb-0001"
            target.parent.mkdir(parents=True)
            target.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(common.VoiceError):
                self.clips()

    def test_config_rejects_unsafe_or_incompatible_options(self):
        for section, key, value in (("voice", "id", "../../voice"), ("encoder", "channels", 2),
                                    ("encoder", "bitrate_kbps", False), ("synthesis", "length_scale", 0),
                                    ("paths", "manifest", "../manifest.json")):
            config = copy.deepcopy(self.config)
            config[section][key] = value
            path = self.root / "config.json"
            path.write_text(json.dumps(config))
            with self.subTest(key=key), self.assertRaises(common.VoiceError):
                common.load_config(path, self.root)

    def test_normalization_preserves_accents_and_punctuation(self):
        self.assertEqual(common.normalized("  café's\n \t\"line\".  "), "café's \"line\".")

    def write_origins(self):
        path = self.root / "data/spelling_origin_languages.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"french": {"text": "French"}, "latin": {"text": "Latin"}}))
        self.metadata.update(origin_languages=["french"], origin_explanation="A sourced explanation.",
                             origin_sources=["https://example.org/source"])
        self.write_page("part-01/words/queue.md", self.metadata)
        return path

    def test_shared_origins_deduplicate_and_explanation_edits_do_not_synthesize(self):
        path = self.write_origins()
        self.write_page("part-01/words/second.md", dict(self.metadata, id="sb-0002"))
        shared = [clip for clip in self.clips() if clip.word_id == "shared"]
        self.assertEqual(len(shared), 1)
        self.assertEqual(shared[0].word_ids, ("sb-0001", "sb-0002"))
        self.assertEqual(shared[0].url, "audio/spelling/shared/origins/french.mp3")
        self.assertEqual(self.run_generation(), 0)
        self.assertEqual(len(self.published), 9)
        self.metadata["origin_explanation"] = "A revised explanation, never spoken."
        self.write_page("part-01/words/queue.md", self.metadata)
        self.assertEqual(self.run_generation(), 0)
        self.assertEqual(len(self.published), 9)
        path.write_text(json.dumps({"french": {"text": "French language"}}))
        self.assertEqual(self.run_generation(), 0)
        self.assertEqual(self.published[9:], [("shared", "origins/french")])
        self.assertEqual(generate.load_manifest(self.root / "data/spelling_audio.json")["schema_version"], 1)

    def test_selected_word_includes_only_its_shared_dependencies(self):
        self.write_origins()
        self.write_page("part-01/words/second.md", dict(self.metadata, id="sb-0002", origin_languages=["latin"]))
        with mock.patch.object(generate, "generate", return_value=0) as synthesis:
            self.assertEqual(generate.main(["--id", "sb-0001"], self.root), 0)
        selected = synthesis.call_args.args[3]
        self.assertEqual({(clip.word_id, clip.key) for clip in selected if clip.word_id == "shared"}, {("shared", "origins/french")})
        self.assertEqual(len(selected), 5)

    def test_invalid_origin_metadata_is_rejected(self):
        path = self.write_origins()
        for change in ({"origin_languages": ["unknown"]}, {"origin_languages": ["french", "french"]},
                       {"origin_languages": "French"}, {"origin_explanation": []},
                       {"origin_sources": []}, {"origin_sources": ["javascript:alert(1)"]},
                       {"origin_sources": ["https://"]}, {"origins": []},
                       {"manual_audio": {"origins/french": "manual.mp3"}}):
            self.write_page("part-01/words/queue.md", dict(self.metadata, **change))
            with self.subTest(change=change), self.assertRaises(common.VoiceError):
                self.clips()
        self.write_page("part-01/words/queue.md", self.metadata)
        for catalog in ([], {"../outside": {"text": "French"}}, {"french": {"text": ""}}):
            path.write_text(json.dumps(catalog))
            with self.assertRaises(common.VoiceError):
                self.clips()

    def test_shared_manifest_rejects_nonorigin_keys(self):
        path = self.root / "data/spelling_audio.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"schema_version": 1, "clips": {"shared": {"word": {}}}}))
        with self.assertRaises(common.VoiceError):
            generate.load_manifest(path)

    def test_fingerprint_invalidates_text_profile_and_manual_source(self):
        clip = self.clips()[0]
        baseline = generate.expected_entry(clip, self.context)["fingerprint"]
        self.assertNotEqual(baseline, generate.expected_entry(common.Clip(clip.word_id, clip.key, "Changed"), self.context)["fingerprint"])
        self.assertNotEqual(baseline, generate.expected_entry(clip, {"signature": "b" * 64})["fingerprint"])
        source = self.root / "manual.mp3"
        source.write_bytes(b"first")
        manual = common.Clip(clip.word_id, clip.key, clip.text, source)
        first = generate.expected_entry(manual, self.context)["fingerprint"]
        source.write_bytes(b"second")
        self.assertNotEqual(first, generate.expected_entry(manual, self.context)["fingerprint"])

    def test_unchanged_batch_skips_and_model_loads_once(self):
        self.assertEqual(self.run_generation(), 0)
        self.assertEqual(self.runner_loads, 1)
        self.assertEqual(len(self.published), 4)
        self.assertEqual(self.run_generation(), 0)
        self.assertEqual(self.runner_loads, 1)
        self.assertEqual(len(self.published), 4)

    def test_only_changed_clue_regenerates_and_reordering_is_stable(self):
        self.run_generation()
        metadata = copy.deepcopy(self.metadata)
        metadata["definitions"][0]["text"] = "Changed definition."
        self.write_page("part-01/words/queue.md", metadata)
        self.run_generation()
        self.assertEqual(self.published[4:], [("sb-0001", "definitions/primary")])
        metadata["definitions"].append({"id": "second", "text": "Second meaning."})
        self.write_page("part-01/words/queue.md", metadata)
        self.run_generation()
        count = len(self.published)
        metadata["definitions"].reverse()
        self.write_page("part-01/words/queue.md", metadata)
        self.run_generation()
        self.assertEqual(len(self.published), count)

    def test_missing_or_modified_output_regenerates(self):
        self.run_generation()
        clip = self.clips()[0]
        clip.output(self.root).unlink()
        self.run_generation()
        self.assertEqual(len(self.published), 5)
        clip.output(self.root).write_bytes(b"replaced")
        self.run_generation()
        self.assertEqual(len(self.published), 6)

    def test_force_preserves_explicit_manual_audio(self):
        source = self.root / "manual.mp3"
        source.write_bytes(b"reviewed manual source")
        self.write_page("part-01/words/queue.md", dict(self.metadata, manual_audio={"word": "manual.mp3"}))
        self.run_generation()
        self.config["force"] = True
        self.run_generation()
        self.assertEqual(len(self.published), 7)
        self.assertEqual((self.root / "static/audio/spelling/sb-0001/word.mp3").read_bytes(), source.read_bytes())
        self.assertEqual(self.manifest()["clips"]["sb-0001"]["word"]["provenance"], "manual")

    def test_single_id_preserves_unrelated_entries_and_invalidates_mixed_profiles(self):
        self.write_page("part-01/words/other.md", dict(self.metadata, id="sb-0002"))
        self.run_generation()
        before = copy.deepcopy(self.manifest()["clips"]["sb-0002"])
        selected = [clip for clip in self.clips() if clip.word_id == "sb-0001"]
        self.run_generation(selected)
        self.assertEqual(self.manifest()["clips"]["sb-0002"], before)
        self.context = dict(self.context, signature="b" * 64, public={"settings_fingerprint": "b" * 64})
        self.run_generation(selected)
        self.assertTrue(all(entry["status"] == "stale" for entry in self.manifest()["clips"]["sb-0002"].values()))

    def test_failure_preserves_old_file_but_never_old_success(self):
        self.run_generation()
        clip = self.clips()[0]
        before = clip.output(self.root).read_bytes()
        self.config["force"] = True
        original = self.publish
        def failing(root, current, config, context, runner):
            if current.key == clip.key:
                raise common.VoiceError("Encoder failed")
            return original(root, current, config, context, runner)
        with mock.patch.object(generate, "publish_clip", side_effect=failing):
            result = generate.generate(self.root, self.config, self.clips(), self.clips(), lambda config, root: self.context, self.runner)
        self.assertEqual(result, 1)
        self.assertEqual(clip.output(self.root).read_bytes(), before)
        self.assertEqual(self.manifest()["clips"][clip.word_id][clip.key]["status"], "failed")

    def test_shared_environment_failure_marks_requested_clips_failed(self):
        self.run_generation()
        with self.assertRaises(common.VoiceError):
            generate.generate(self.root, self.config, self.clips(), self.clips(),
                              context_factory=mock.Mock(side_effect=common.VoiceError("Missing model")))
        self.assertTrue(all(entry["status"] == "failed" for entry in self.manifest()["clips"]["sb-0001"].values()))

    def test_dry_run_and_list_do_not_write_or_need_synthesis_dependencies(self):
        before = {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        with mock.patch.object(generate, "environment", side_effect=common.VoiceError("No model")), mock.patch.object(generate, "generate") as synthesis:
            self.assertEqual(generate.main(["--all", "--dry-run"], self.root), 0)
            self.assertEqual(generate.main(["--list"], self.root), 0)
            synthesis.assert_not_called()
        after = {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(before, after)
        self.assertFalse((self.root / "scripts/voice/.cache").exists())

    def test_single_id_selection_unknown_ids_and_readonly_check(self):
        self.write_page("part-01/words/other.md", dict(self.metadata, id="sb-0002"))
        with mock.patch.object(generate, "generate", return_value=0) as synthesis:
            self.assertEqual(generate.main(["--id", "sb-0001"], self.root), 0)
            self.assertEqual({clip.word_id for clip in synthesis.call_args.args[3]}, {"sb-0001"})
        self.assertEqual(generate.main(["--id", "sb-9999"], self.root), 2)
        self.run_generation()
        before = (self.root / "data/spelling_audio.json").read_bytes()
        with mock.patch.object(generate, "environment", return_value=self.context):
            self.assertEqual(generate.main(["--check", "--all"], self.root), 0)
            self.clips()[0].output(self.root).unlink()
            self.assertEqual(generate.main(["--check", "--all"], self.root), 1)
        self.assertEqual((self.root / "data/spelling_audio.json").read_bytes(), before)

    def test_lock_refuses_concurrent_writer(self):
        with common.generation_lock(self.root):
            with self.assertRaisesRegex(common.VoiceError, "Another voice"):
                with common.generation_lock(self.root):
                    pass

    def test_missing_tools_and_model_are_actionable(self):
        with mock.patch.object(generate.shutil, "which", return_value=None):
            with self.assertRaisesRegex(common.VoiceError, "Missing ffmpeg"):
                generate.environment(self.config, self.root)
        packages = {"piper-tts": "1.8.0", "onnxruntime": "fixture", "numpy": "fixture"}
        with mock.patch.object(generate.importlib.metadata, "version", side_effect=packages.__getitem__), mock.patch.object(generate, "run_command", return_value=SimpleNamespace(stdout="tool version fixture")):
            with self.assertRaisesRegex(common.VoiceError, "Missing voice asset"):
                generate.environment(self.config, self.root)

    def test_environment_fingerprint_covers_model_config_and_settings(self):
        directory = self.root / self.config["voice"]["model_dir"]
        directory.mkdir(parents=True)
        identity = self.config["voice"]["id"]
        names = {"model_sha256": f"{identity}.onnx", "model_config_sha256": f"{identity}.onnx.json", "model_card_sha256": f"{identity}.MODEL_CARD"}
        for filename in names.values():
            (directory / filename).write_bytes(b"fixture asset")
        receipt = {"schema_version": 1, "model_id": identity, **{field: common.file_hash(directory / filename) for field, filename in names.items()}}
        (directory / f"{identity}.assets.json").write_text(json.dumps(receipt))
        with mock.patch.object(generate.importlib.metadata, "version", side_effect=lambda name: "1.8.0" if name == "piper-tts" else "fixture"), mock.patch.object(generate, "run_command", return_value=SimpleNamespace(stdout="tool version fixture")):
            first = generate.environment(self.config, self.root)
            self.config["synthesis"]["length_scale"] = 1.2
            second = generate.environment(self.config, self.root)
            self.assertNotEqual(first["signature"], second["signature"])
            self.config["encoder"]["bitrate_kbps"] = 96
            third = generate.environment(self.config, self.root)
            self.assertNotEqual(second["signature"], third["signature"])
            (directory / names["model_sha256"]).write_bytes(b"changed")
            with self.assertRaisesRegex(common.VoiceError, "checksum changed"):
                generate.environment(self.config, self.root)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/ffprobe required")
    def test_real_encoder_with_mocked_synthesis_and_atomic_failure_cleanup(self):
        class SilentRunner:
            def synthesize(self, text, output):
                with wave.open(str(output), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(22050)
                    wav.writeframes(b"\x00\x00" * 4410)
        clip = self.clips()[0]
        checksum = generate.publish_clip(self.root, clip, self.config, self.context, SilentRunner())
        metadata = generate.inspect_audio(clip.output(self.root), self.context["ffprobe"])
        self.assertEqual(metadata["streams"][0]["sample_rate"], "22050")
        self.assertEqual(checksum, common.file_hash(clip.output(self.root)))
        before = clip.output(self.root).read_bytes()
        with mock.patch.object(generate, "run_command", side_effect=common.VoiceError("Encoding failed")):
            with self.assertRaises(common.VoiceError):
                generate.publish_clip(self.root, clip, self.config, self.context, SilentRunner())
        self.assertEqual(clip.output(self.root).read_bytes(), before)
        self.assertFalse(list(clip.output(self.root).parent.glob(".voice-*")))


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="qna-bootstrap-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = json.loads((VOICE_DIRECTORY / "config.json").read_text())
        self.identity = self.config["voice"]["id"]
        self.directory = self.root / self.config["voice"]["model_dir"]

        class FakeVoice:
            def load(model, config_path=None):
                return None

            def synthesize_wav(self, text, destination, syn_config=None):
                return None

        def download(identity, download_dir):
            (download_dir / f"{identity}.onnx").write_bytes(b"fixture model")
            (download_dir / f"{identity}.onnx.json").write_text(json.dumps({"audio": {"sample_rate": 22050}}))

        modules = {"piper": SimpleNamespace(PiperVoice=FakeVoice),
                   "piper.config": SimpleNamespace(SynthesisConfig=lambda **settings: settings),
                   "piper.download_voices": SimpleNamespace(download_voice=download)}
        patches = (mock.patch.dict(sys.modules, modules),
                   mock.patch.object(bootstrap.importlib.metadata, "version", return_value="1.8.0"),
                   mock.patch.object(bootstrap, "urlopen", side_effect=lambda *args, **kwargs: io.BytesIO(b"Model card")),
                   mock.patch.object(bootstrap.socket, "setdefaulttimeout"),
                   contextlib.redirect_stdout(io.StringIO()))
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for patch in patches:
            self.stack.enter_context(patch)

    def test_install_records_checksums_and_repeat_avoids_download(self):
        bootstrap.install(self.config, self.root)
        receipt = json.loads((self.directory / f"{self.identity}.assets.json").read_text())
        self.assertEqual(receipt["model_sha256"], common.file_hash(self.directory / f"{self.identity}.onnx"))
        self.assertEqual(receipt["dataset_license"], "public domain")
        with mock.patch.object(bootstrap, "urlopen", side_effect=AssertionError("Unexpected download")):
            bootstrap.install(self.config, self.root)

    def test_changed_asset_requires_explicit_restore(self):
        bootstrap.install(self.config, self.root)
        (self.directory / f"{self.identity}.onnx").write_bytes(b"changed")
        with self.assertRaisesRegex(common.VoiceError, "missing/changed"):
            bootstrap.install(self.config, self.root)
        bootstrap.install(self.config, self.root, force=True)
        self.assertEqual((self.directory / f"{self.identity}.onnx").read_bytes(), b"fixture model")

    def test_failed_redownload_or_pin_mismatch_preserves_existing_assets(self):
        bootstrap.install(self.config, self.root)
        before = {path.name: path.read_bytes() for path in self.directory.iterdir()}
        with mock.patch.object(bootstrap, "urlopen", side_effect=OSError("Offline")):
            with self.assertRaises(OSError):
                bootstrap.install(self.config, self.root, force=True)
        self.config["voice"]["expected_model_sha256"] = "0" * 64
        with self.assertRaisesRegex(common.VoiceError, "does not match"):
            bootstrap.install(self.config, self.root, force=True)
        self.assertEqual({path.name: path.read_bytes() for path in self.directory.iterdir()}, before)

    def test_changed_license_metadata_requires_review(self):
        bootstrap.install(self.config, self.root)
        self.config["voice"]["dataset_license"] = "changed"
        with self.assertRaisesRegex(common.VoiceError, "documentation changed"):
            bootstrap.install(self.config, self.root)


class InstalledParserTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("yaml"), "PyYAML is not installed; run voice setup to enable real YAML integration checks")
    def test_safe_yaml_rejects_custom_tags_and_duplicate_keys(self):
        for source in ("value: !!python/object/apply:os.system ['echo unsafe']", "id: first\nid: second"):
            with self.assertRaises(common.VoiceError):
                common.load_yaml(source)

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "PyYAML is not installed; real word-bank parsing awaits dependency installation")
    def test_real_bank_preserves_original_clips_and_adds_shared_origins(self):
        words, clips = common.discover(common.REPOSITORY, common.load_config())
        self.assertEqual(len(words), 249)
        self.assertEqual(len(clips), 1337)
        self.assertEqual(sum(clip.key == "word" or clip.key.endswith("/primary") for clip in clips), 996)
        self.assertEqual(sum(clip.word_id == "shared" for clip in clips), 22)

    def test_help_runs_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, str(VOICE_DIRECTORY / "generate.py"), "--help"], cwd=directory, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("--dry-run", result.stdout)


if __name__ == "__main__":
    unittest.main()
