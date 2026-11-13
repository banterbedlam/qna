import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("hugo"), "Hugo is required")
class SpellingDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="qna-spelling-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for directory in ("layouts", "assets"):
            shutil.copytree(REPOSITORY / directory, self.root / directory)
        shutil.copyfile(REPOSITORY / "hugo.toml", self.root / "hugo.toml")
        self.write_page("_index.md", {"title": "Math Practice"})
        self.write_page("exercises/_index.md", {"title": "Exercises"})
        self.write_page("login.md", {"title": "Teacher Login", "layout": "login"})
        self.write_page("spelling/_index.md", {"title": "Spelling", "type": "spelling"})
        self.part = {
            "title": "Part 01",
            "type": "spelling",
            "layout": "part",
            "spelling_part": True,
            "part_id": "part-01",
            "outputs": ["HTML", "SpellingWords"],
        }
        self.write_page("spelling/part-01/_index.md", self.part)
        self.word = {
            "title": "queue",
            "type": "spelling-word",
            "id": "sb-0001",
            "word": "queue",
            "build": {"render": "never", "list": "always", "publishResources": False},
            "definitions": [{"id": "primary", "text": 'A line at the café\'s "entry".'}],
            "sentences": [{"id": "primary", "text": "We joined the queue."}],
            "parts_of_speech": [{"id": "primary", "text": "noun"}],
        }
        self.write_word()

    def write_page(self, filename, metadata):
        path = self.root / "content" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\n" + json.dumps(metadata, ensure_ascii=False) + "\n---\n", encoding="utf-8")

    def write_word(self, word=None, filename="spelling/part-01/words/sample.md"):
        self.write_page(filename, self.word if word is None else word)

    def build(self, success=True, base_url="https://example.org/"):
        result = subprocess.run(
            ["hugo", "--source", str(self.root), "--destination", str(self.root / "public"),
             "--cacheDir", str(self.root / "cache"), "--baseURL", base_url, "--environment", "production"],
            capture_output=True, text=True, check=False,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("WARN", result.stdout + result.stderr)
            path = self.root / "public/spelling/part-01/words.json"
            return json.loads(path.read_text(encoding="utf-8"))
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def write_manifest(self, **changes):
        payload = b"mock audio bytes\x00\xff"
        path = self.root / "static/audio/spelling/sb-0001/word.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        clip = {
            "status": "success", "source_text": "queue", "fingerprint": "a" * 64,
            "output_sha256": hashlib.sha256(payload).hexdigest(),
            "url": "audio/spelling/sb-0001/word.mp3", "provenance": "generated",
        }
        clip.update(changes)
        manifest = {"schema_version": 1, "clips": {"sb-0001": {"word": clip}}}
        manifest_path = self.root / "data/spelling_audio.json"
        manifest_path.parent.mkdir(exist_ok=True)
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return path

    def test_json_round_trip_and_no_word_html(self):
        dataset = self.build()
        self.assertEqual(dataset["schema_version"], 1)
        self.assertEqual(dataset["words"][0]["definitions"][0]["text"], self.word["definitions"][0]["text"])
        self.assertEqual(dataset["words"][0]["origins"], [])
        self.assertEqual(dataset["words"][0]["audio"], {"available": False})
        self.assertFalse((self.root / "public/spelling/part-01/words/sample/index.html").exists())
        shell = (self.root / "public/spelling/part-01/index.html").read_text()
        self.assertNotIn(self.word["definitions"][0]["text"], shell)
        self.assertIn('data-words-url="/spelling/part-01/words.json"', shell)

    def test_required_fields_and_types(self):
        for field in ("type", "id", "title", "word", "definitions", "sentences", "parts_of_speech"):
            for value in (None, False, 42, "", {}):
                with self.subTest(field=field, value=value):
                    word = copy.deepcopy(self.word)
                    if value is None:
                        del word[field]
                    else:
                        word[field] = value
                    self.write_word(word)
                    self.assertIn(field, self.build(success=False))

    def test_duplicate_global_ids_across_parts(self):
        other_part = dict(self.part, title="Part 02", part_id="part-02")
        self.write_page("spelling/part-02/_index.md", other_part)
        self.write_word(filename="spelling/part-02/words/other.md")
        self.assertIn('duplicate id "sb-0001"', self.build(success=False))

    def test_duplicate_part_ids(self):
        self.write_page("spelling/part-02/_index.md", self.part)
        self.assertIn("duplicate part_id", self.build(success=False))

    def test_invalid_ids(self):
        for identity in ("../../escape", "suite", "sb-1", "SB-0001"):
            with self.subTest(identity=identity):
                self.write_word(dict(self.word, id=identity))
                self.assertIn("invalid id", self.build(success=False))

    def test_clue_validation(self):
        for clues, message in (
            ([], "nonempty list"),
            (["text"], "entries must contain"),
            ([{"id": "../bad", "text": "text"}], "invalid definitions clue"),
            ([{"id": "primary", "text": "   "}], "empty text"),
            ([{"id": "primary", "text": False}], "nonempty strings"),
            (self.word["definitions"] * 2, "duplicate definitions clue id"),
        ):
            with self.subTest(clues=clues):
                self.write_word(dict(self.word, definitions=clues))
                self.assertIn(message, self.build(success=False))

    def test_optional_field_validation(self):
        for field, value in (("difficulty", 4), ("difficulty", True), ("difficulty", 1.5),
                             ("pronunciation_text", 10), ("pronunciation_text", "  "),
                             ("manual_audio", []), ("manual_audio", {"word": False}), ("origins", "Latin")):
            with self.subTest(field=field, value=value):
                self.write_word(dict(self.word, **{field: value}))
                self.assertIn(field, self.build(success=False))

    def test_valid_optional_fields(self):
        self.write_word(dict(self.word, difficulty=2, pronunciation_text="queue", manual_audio={"word": "static/recordings/manual.mp3"}))
        self.assertEqual(self.build()["words"][0]["difficulty"], 2)

    def test_sentence_requires_target(self):
        for sentence in ("We waited patiently.", "We were queueing."):
            with self.subTest(sentence=sentence):
                self.write_word(dict(self.word, sentences=[{"id": "primary", "text": sentence}]))
                self.assertIn("must contain the word", self.build(success=False))

    def test_missing_and_malformed_manifests_are_optional(self):
        path = self.root / "data/spelling_audio.json"
        path.parent.mkdir(exist_ok=True)
        for manifest in ([], {}, {"schema_version": 2, "clips": {}}, {"schema_version": 1, "clips": []}):
            with self.subTest(manifest=manifest):
                path.write_text(json.dumps(manifest))
                self.assertFalse(self.build()["words"][0]["audio"]["available"])

    def test_only_public_voice_provenance_is_exported(self):
        self.write_manifest()
        path = self.root / "data/spelling_audio.json"
        manifest = json.loads(path.read_text())
        manifest["voice"] = {"model_id": "en_US-lessac-medium", "model_path": "/private/model.onnx"}
        path.write_text(json.dumps(manifest))
        self.assertEqual(self.build()["voice"], {"model_id": "en_US-lessac-medium"})

    def test_word_requires_part(self):
        (self.root / "content/spelling/part-01/words/sample.md").unlink()
        self.write_word(filename="spelling/words/orphan.md")
        self.assertIn("exactly one spelling part", self.build(success=False))

    def test_part_isolation_nested_words_and_plural_clues(self):
        second = dict(self.word, id="sb-0002")
        second["definitions"] = self.word["definitions"] + [{"id": "second", "text": "Another meaning."}]
        self.write_word(second, "spelling/part-01/words/nested/second.md")
        self.write_page("spelling/part-02/_index.md", dict(self.part, title="Part 02", part_id="part-02"))
        self.write_word(dict(self.word, id="sb-0003"), "spelling/part-02/words/third.md")
        dataset = self.build()
        self.assertEqual([word["id"] for word in dataset["words"]], ["sb-0001", "sb-0002"])
        self.assertEqual(len(dataset["words"][1]["definitions"]), 2)
        other = json.loads((self.root / "public/spelling/part-02/words.json").read_text())
        self.assertEqual([word["id"] for word in other["words"]], ["sb-0003"])

    def test_empty_part(self):
        (self.root / "content/spelling/part-01/words/sample.md").unlink()
        self.assertEqual(self.build()["words"], [])

    def test_audio_subpath_and_output_checksum(self):
        self.write_manifest()
        audio = self.build(base_url="https://example.org/practice/")["words"][0]["audio"]
        self.assertTrue(audio["available"])
        self.assertEqual(audio["url"], "/practice/audio/spelling/sb-0001/word.mp3")

    def test_missing_audio_file(self):
        self.write_manifest().unlink()
        self.assertFalse(self.build()["words"][0]["audio"]["available"])

    def shared_origins(self):
        audio = self.write_manifest()
        catalog = {"french": {"text": "French"}, "latin": {"text": "Latin"}}
        (self.root / "data/spelling_origin_languages.json").write_text(json.dumps(catalog))
        metadata = dict(self.word, origin_languages=["french", "latin"], origin_explanation="From a sourced French word.",
                        origin_sources=["https://example.org/etymology"])
        self.write_word(metadata)
        self.write_word(dict(metadata, id="sb-0002"), "spelling/part-01/words/second.md")
        shared = self.root / "static/audio/spelling/shared/origins/french.mp3"
        shared.parent.mkdir(parents=True)
        shared.write_bytes(audio.read_bytes())
        path = self.root / "data/spelling_audio.json"
        manifest = json.loads(path.read_text())
        manifest["clips"]["shared"] = {"origins/french": dict(manifest["clips"]["sb-0001"]["word"],
            source_text="French", url="audio/spelling/shared/origins/french.mp3")}
        path.write_text(json.dumps(manifest))
        return metadata

    def test_shared_origin_urls_multiple_languages_and_text_only_explanation(self):
        metadata = self.shared_origins()
        bank = self.build(base_url="https://example.org/practice/")
        first, second = bank["words"]
        self.assertEqual(first["origins"], second["origins"])
        self.assertEqual(first["origins"][0]["audio"]["url"], "/practice/audio/spelling/shared/origins/french.mp3")
        self.assertEqual(first["origins"][0]["text"], "French")
        self.assertFalse(first["origins"][1]["audio"]["available"])
        self.assertEqual(first["origin_explanation"], metadata["origin_explanation"])
        self.assertNotIn("audio", first["origin_explanation"])
        self.write_word(dict(metadata, origin_explanation="An edited explanation."))
        self.assertTrue(self.build()["words"][0]["origins"][0]["audio"]["available"])
        (self.root / "data/spelling_origin_languages.json").write_text(json.dumps({"french": {"text": "French language"}, "latin": {"text": "Latin"}}))
        self.assertFalse(self.build()["words"][0]["origins"][0]["audio"]["available"])

    def test_origin_metadata_validation(self):
        metadata = self.shared_origins()
        for change in ({"origin_languages": "French"}, {"origin_languages": ["missing"]},
                       {"origin_languages": ["french", "french"]}, {"origin_explanation": []},
                       {"origin_sources": []}, {"origin_sources": ["javascript:alert(1)"]}, {"origins": []}):
            self.write_word(dict(metadata, **change))
            with self.subTest(change=change):
                self.assertIn("Spelling word", self.build(success=False))
        self.write_word(metadata)
        (self.root / "data/spelling_origin_languages.json").write_text(json.dumps({"../escape": {"text": "French"}}))
        self.assertIn("origin language", self.build(success=False))

    def test_untrusted_or_stale_manifest(self):
        for changes in ({"status": "failed"}, {"source_text": "old spelling"},
                        {"url": "../outside.mp3"}, {"output_sha256": "0" * 64},
                        {"fingerprint": ""}, {"provenance": "unknown"}):
            with self.subTest(changes=changes):
                self.write_manifest(**changes)
                self.assertFalse(self.build()["words"][0]["audio"]["available"])

    def test_pronunciation_override_invalidates_audio(self):
        self.write_manifest()
        self.write_word(dict(self.word, pronunciation_text="cue"))
        self.assertFalse(self.build()["words"][0]["audio"]["available"])

    def test_clue_audio_normalization(self):
        path = self.write_manifest()
        metadata_path = self.root / "data/spelling_audio.json"
        manifest = json.loads(metadata_path.read_text())
        clip = dict(manifest["clips"]["sb-0001"]["word"])
        clue_path = path.parent / "definitions/primary.mp3"
        clue_path.parent.mkdir()
        clue_path.write_bytes(path.read_bytes())
        clip["url"] = "audio/spelling/sb-0001/definitions/primary.mp3"
        clip["source_text"] = "A line with spaces."
        manifest["clips"]["sb-0001"]["definitions/primary"] = clip
        metadata_path.write_text(json.dumps(manifest))
        self.write_word(dict(self.word, definitions=[{"id": "primary", "text": "  A line\nwith   spaces.  "}]))
        self.assertTrue(self.build()["words"][0]["definitions"][0]["audio"]["available"])


class PartOneSourceTests(unittest.TestCase):
    def test_complete_bank_has_two_examples_and_sourced_origin_explanations(self):
        files = list((REPOSITORY / "content/spelling/part-01/words").glob("*.md"))
        for path in files:
            with self.subTest(word=path.stem):
                text = path.read_text()
                sentences = text.split("sentences:\n", 1)[1].split("parts_of_speech:\n", 1)[0]
                self.assertEqual(sentences.count("  - id:"), 2)
                self.assertRegex(text, r'(?m)^origin_explanation: ".+"$')
                self.assertIn("origin_languages: [", text)
                self.assertIn("origin_sources:\n", text)
                self.assertRegex(text.split("origin_sources:\n", 1)[1], r'(?m)^  - "https://[^\s]+"$')

    def test_normalized_source_matches_published_records(self):
        source = (REPOSITORY / ".plans/spellingbee/examples-01.txt").read_text()
        normalized = source.replace("accommodate accomplished", "accommodate,accomplished")
        expected = list(dict.fromkeys(word.strip() if word.strip() == "February" else word.strip().lower()
                                      for word in normalized.split(",") if word.strip()))
        files = list((REPOSITORY / "content/spelling/part-01/words").glob("*.md"))
        actual = []
        identities = []
        for path in files:
            text = path.read_text()
            actual.append(json.loads(re.search(r'^word: (.+)$', text, re.MULTILINE)[1]))
            identities.append(json.loads(re.search(r'^id: (.+)$', text, re.MULTILINE)[1]))
        self.assertEqual(len(actual), 249)
        self.assertCountEqual(actual, expected)
        self.assertEqual(len(set(identities)), len(identities))


if __name__ == "__main__":
    unittest.main()
