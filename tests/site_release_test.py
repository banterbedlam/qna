import base64
import copy
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from urllib.parse import unquote, urlsplit


REPOSITORY = Path(__file__).resolve().parents[1]
CHROME = shutil.which("google-chrome") or shutil.which("chromium")


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        self.tags.append((tag, dict(attributes)))


@unittest.skipUnless(shutil.which("hugo"), "Hugo is required")
class SiteReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="qna-release-test-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        cls.builds = {}
        for prefix in ("/", "/practice/"):
            destination = cls.directory / ("root" if prefix == "/" else "subpath")
            command = ["hugo", "--source", str(REPOSITORY), "--destination", str(destination),
                       "--cacheDir", str(cls.directory / "cache"), "--environment", "production",
                       "--baseURL", "https://example.org" + prefix]
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
            if result.returncode or "WARN" in result.stdout + result.stderr:
                raise AssertionError(result.stdout + result.stderr)
            cls.builds[prefix] = destination

    def test_local_links_assets_integrity_and_subpath(self):
        for prefix, destination in self.builds.items():
            for page in destination.rglob("*.html"):
                for tag, attributes in Tags(page.read_text()).tags:
                    for field in ("src", "href", "data-words-url"):
                        address = attributes.get(field, "")
                        parsed = urlsplit(address)
                        if not address or address.startswith("#") or parsed.scheme or parsed.netloc:
                            continue
                        with self.subTest(prefix=prefix, page=str(page.relative_to(destination)), address=address):
                            self.assertTrue(parsed.path.startswith(prefix), address)
                            if prefix != "/":
                                self.assertNotIn("/practice/practice/", parsed.path)
                            target = destination / unquote(parsed.path.removeprefix(prefix))
                            if target.is_dir():
                                target /= "index.html"
                            self.assertTrue(target.is_file(), address)
                            if "integrity" in attributes:
                                expected = "sha256-" + base64.b64encode(hashlib.sha256(target.read_bytes()).digest()).decode()
                                self.assertEqual(attributes["integrity"], expected)

    def test_word_bank_and_route_isolation(self):
        for prefix, destination in self.builds.items():
            bank = json.loads((destination / "spelling/part-01/words.json").read_text())
            self.assertEqual(len(bank["words"]), 249)
            self.assertEqual(len({word["id"] for word in bank["words"]}), 249)
            self.assertEqual(len(list((destination / "spelling").rglob("*.html"))), 2)
            self.assertFalse((destination / "spelling/part-01/words").exists())
            for word in bank["words"]:
                self.assertEqual(word["part_id"], "part-01")
                recordings = [word["audio"]] + [clue["audio"] for field in ("definitions", "sentences", "parts_of_speech", "origins") for clue in word.get(field, [])]
                for recording in recordings:
                    if recording["available"]:
                        self.assertTrue(recording["url"].startswith(prefix + "audio/spelling/"))
                        self.assertTrue((destination / recording["url"].removeprefix(prefix)).is_file())
            part = (destination / "spelling/part-01/index.html").read_text()
            self.assertLess(part.index("Start Quiz"), part.index('id="word-bank-title"'))
            self.assertIn("spell the word aloud", part)
            self.assertIn("not graded", part)
            self.assertFalse(any(tag in ("input", "form", "textarea") for tag, attributes in Tags(part).tags))

    def test_math_topic_navigation_and_counts(self):
        topics = {"lcm-and-gcf": (1, 20), "square-roots": (1, 20), "multiplier": (14, 350)}
        for prefix, destination in self.builds.items():
            home = (destination / "index.html").read_text()
            math = (destination / "math/index.html").read_text()
            self.assertIn('href="' + prefix + 'math/">See all</a>', home)
            self.assertIn('href="' + prefix + 'spelling/">Open Spelling</a>', home)
            self.assertEqual(home.count('class="group-card"'), 3)
            self.assertEqual(math.count('class="group-card"'), 3)
            self.assertIn("3 topics · 390 questions", math)
            self.assertFalse((destination / "exercises").exists())
            for slug, (sets, questions) in topics.items():
                route = prefix + "math/" + slug + "/"
                self.assertIn('href="' + route + '"', home)
                self.assertIn('href="' + route + '"', math)
                topic = (destination / "math" / slug / "index.html").read_text()
                self.assertEqual(topic.count('class="group-card"'), sets)
                self.assertIn(f"{sets} {'set' if sets == 1 else 'sets'} · {questions} questions", topic)
                links = [attrs["href"] for tag, attrs in Tags(topic).tags
                         if attrs.get("class") == "group-card__link"]
                for link in links:
                    group = (destination / link.removeprefix(prefix) / "index.html").read_text()
                    self.assertIn('href="' + route + '">Back to ', group)
                    count = 25 if slug == "multiplier" else 20
                    self.assertEqual(group.count("data-answer-tabs"), count)

    def test_math_login_and_scoped_assets_remain_present(self):
        for destination in self.builds.values():
            question = destination / "math/lcm-and-gcf/lcm-and-gcf-01/001/index.html"
            self.assertTrue(question.is_file())
            source = question.read_text()
            self.assertIn("data-teacher-only", source)
            self.assertIn("data-answer-tabs", source)
            self.assertIn("katex@0.16.22", source)
            self.assertNotIn("spelling.min.", source)
            self.assertFalse((destination / "math/lcm-and-gcf/not-ready-sample").exists())
            self.assertFalse((destination / "math/lcm-and-gcf/lcm-and-gcf-01/not-ready-question").exists())
            login = (destination / "login/index.html").read_text()
            self.assertIn("data-login-form", login)
            self.assertNotIn("spelling.min.", login)

    def browser_case(self, mode, prefix="/", mobile=False):
        if not CHROME:
            self.skipTest("Headless Chrome/Chromium is not installed")
        if getattr(type(self), "browser_unavailable_reason", None):
            self.skipTest(type(self).browser_unavailable_reason)
        destination = self.builds[prefix]
        route = {"login": "login/index.html", "math": "math/lcm-and-gcf/lcm-and-gcf-01/001/index.html"}.get(mode, "spelling/part-01/index.html")
        page = (destination / route).read_text()
        dataset = copy.deepcopy(json.loads((destination / "spelling/part-01/words.json").read_text()))
        for index, word in enumerate(dataset["words"]):
            for recording in [word] + [clue for field in ("definitions", "sentences", "parts_of_speech", "origins") for clue in word.get(field, [])]:
                recording["audio"] = {"available": False}
                if mode != "unrecorded" and index < 12:
                    recording["audio"] = {"available": True, "url": prefix + "audio/spelling/" + word["id"] + "/word.mp3"}
        fixture = json.dumps({"mode": mode, "dataset": dataset}).replace("<", "\\u003c")
        setup = "window.releaseFixture = " + fixture + ";" + """
localStorage.removeItem('math-practice.teacher-auth');
if (['teacher', 'math'].includes(releaseFixture.mode)) localStorage.setItem('math-practice.teacher-auth', 'true');
releaseFixture.requests = []; releaseFixture.players = [];
window.fetch = async function (address) {
  releaseFixture.requests.push(address);
  return {ok: true, json: async function () { return releaseFixture.dataset; }};
};
window.Audio = class extends EventTarget {
  constructor() { super(); this.paused = true; releaseFixture.players.push(this); }
  play() { this.paused = false; this.dispatchEvent(new Event('playing')); return Promise.resolve(); }
  pause() { this.paused = true; }
  removeAttribute(name) { if (name === 'src') this.src = ''; }
  load() {}
};
"""
        page = page.replace("<head>", "<head><script>" + setup + "</script>", 1)

        def stylesheet(match):
            address = match[1]
            if not address.startswith(prefix):
                return ""
            return "<style>" + (destination / address.removeprefix(prefix)).read_text() + "</style>"

        def script(match):
            address = match[1]
            if not address.startswith(prefix):
                return ""
            return "<script>" + (destination / address.removeprefix(prefix)).read_text() + "</script>"

        page = re.sub(r'<link rel="stylesheet" href="([^"]+)"[^>]*>', stylesheet, page)
        page = re.sub(r'<script defer src="([^"]+)"[^>]*></script>', script, page)
        if mobile:
            page = page.replace("</head>", "<style>html{font-size:200%}body{font-size:34px}</style></head>")
        checks = (REPOSITORY / "tests/support/release_browser_checks.js").read_text()
        page = page.replace("</body>", "<script>" + checks + "</script></body>")
        if mobile:
            page = '<!doctype html><html><body><iframe title="320px enlarged-text fixture" style="width:320px;height:900px;border:0" srcdoc="' + escape(page, quote=True) + '"></iframe>' + """
<script>
window.addEventListener('message', function (event) {
  if (event.source !== document.querySelector('iframe').contentWindow || !event.data.releaseVerification) return;
  var report = document.createElement('pre');
  report.id = 'release-verification';
  report.textContent = event.data.releaseVerification;
  document.body.appendChild(report);
});
</script></body></html>
"""
        fixture_path = self.directory / (mode + ("-mobile" if mobile else "") + ".html")
        fixture_path.write_text(page)
        command = [CHROME, "--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                   "--disable-background-networking", "--no-first-run", "--disable-extensions",
                   "--user-data-dir=" + str(self.directory / (fixture_path.stem + "-profile")),
                   "--window-size=" + ("320,900" if mobile else "1000,900"),
                   "--virtual-time-budget=5000", "--dump-dom", fixture_path.as_uri()]
        result = subprocess.run(command, capture_output=True, text=True, timeout=45)
        if result.returncode and "socket.cc" in result.stderr and "Operation not permitted" in result.stderr:
            type(self).browser_unavailable_reason = "Environment denies Chrome socket operations; browser assertions remain unverified"
            self.skipTest(type(self).browser_unavailable_reason)
        self.assertEqual(result.returncode, 0, result.stderr[-3000:])
        report = re.search(r'<pre id="release-verification">(.*?)</pre>', result.stdout, re.DOTALL)
        self.assertIsNotNone(report, result.stderr[-2000:] + result.stdout[-2000:])
        report = json.loads(unescape(report[1]))
        self.assertGreater(report["checks"], 0)
        self.assertEqual(report["failures"], [], report)

    def test_browser_unrecorded_bank(self):
        self.browser_case("unrecorded")

    def test_browser_student_full_flow(self):
        self.browser_case("student")

    def test_browser_teacher_full_flow_and_role_change(self):
        self.browser_case("teacher", prefix="/practice/")

    def test_browser_narrow_enlarged_text(self):
        self.browser_case("student", mobile=True)

    def test_browser_login_and_math_tabs(self):
        self.browser_case("login")
        self.browser_case("math", prefix="/practice/")


if __name__ == "__main__":
    unittest.main()
