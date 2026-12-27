"""Tests for docs-qa. Run: python3 -m unittest discover -s ~/.claude/scripts/tests"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import docs_qa as dq  # noqa: E402


def write(root: Path, name: str, body: str) -> Path:
	path = root / name
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(body, encoding="utf-8")
	return path


def check(root: Path, name: str) -> list[dq.Finding]:
	doc = dq.parse_document(root / name, root, (root / name).read_text(encoding="utf-8"))
	ctx = dq.Context(root, dq.Config(excludes=[]), [], dict(dq.CANARY_LINKS))
	ctx.docs[doc.path.resolve()] = doc
	return dq.check_doc(doc, ctx)


class CanaryTest(unittest.TestCase):
	def test_every_rule_fires_and_clean_passes(self):
		self.assertEqual(dq.canary(), 0)


class ParserTest(unittest.TestCase):
	def test_balanced_fence_with_info_closes(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n```python\nx = 1\n```\n\n```\ny\n```\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			self.assertIsNone(doc.fence_open)

	def test_quote_masks_content_but_not_secrets(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n> ```\n> code\n> ```\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			self.assertTrue(doc.masked[3])

	def test_setext_and_explicit_anchor(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "Title\n=====\n\n## Section {#custom}\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			self.assertEqual([h.level for h in doc.headings], [1, 2])
			self.assertIn("custom", doc.anchors)

	def test_table_widths_and_header(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n| A |  |\n|---|---|\n| 1 | 2 |\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			self.assertEqual(doc.tables[0].widths, [2, 2])
			self.assertEqual(doc.tables[0].empty_header, [1])

	def test_reference_link_resolves(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n[one][ref]\n\n[ref]: https://example.com\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			self.assertIn("ref", doc.used_definitions)
			self.assertTrue(any(link.target == "https://example.com" for link in doc.links))

	def test_front_matter_is_masked(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "---\ntitle: x\n---\n\n# T\n\ntext\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			self.assertTrue(all(doc.masked[:3]))
			self.assertFalse(doc.masked[6])


class RuleTest(unittest.TestCase):
	def test_dash_in_code_is_not_prose(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n```\na — b\n```\n")
			self.assertFalse(any(f.rule == "TY001" for f in check(root, "a.md")))

	def test_secret_value_is_not_echoed(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nAKIAIOSFODNN7EXAMPLE\n")
			findings = [f for f in check(root, "a.md") if f.rule == "SEC002"]
			self.assertTrue(findings)
			self.assertNotIn("IOSFODNN7EXAMPLE", findings[0].message)

	def test_case_mismatch_is_separate_from_dead(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "Target.md", "# T\n")
			write(root, "a.md", "# T\n\n[a](target.md)\n")
			rules = {f.rule for f in check(root, "a.md")}
			self.assertIn("LINK007", rules)
			self.assertNotIn("LINK001", rules)

	def test_anchor_checks_use_target_headings(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "t.md", "# A heading\n")
			write(root, "a.md", "# T\n\n[ok](t.md#a-heading) [bad](#nowhere)\n")
			rules = {f.rule for f in check(root, "a.md")}
			self.assertIn("LINK002", rules)
			self.assertNotIn("LINK001", rules)

	def test_ignore_directive_expires(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nA — b <!-- docs-qa: ignore TY001 until=2020-01-01 -->\n")
			rules = {f.rule for f in check(root, "a.md")}
			self.assertIn("TY001", rules)
			self.assertIn("IG001", rules)

	def test_disable_block_suppresses_until_enable(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n<!-- docs-qa: disable TY001 -->\n\nA — b\n\n<!-- docs-qa: enable TY001 -->\n\nC — d\n")
			findings = [f for f in check(root, "a.md") if f.rule == "TY001"]
			self.assertEqual(len(findings), 1)

	def test_quoted_slop_is_not_flagged(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", '# T\n\n"world-class" is a phrase this document discusses.\n')
			self.assertFalse(any(f.rule == "SLOP001" for f in check(root, "a.md")))

	def test_slop_outside_quotes_is_an_error(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nThe result is world-class.\n")
			findings = [f for f in check(root, "a.md") if f.rule == "SLOP001"]
			self.assertEqual(findings[0].severity, "error")


class ConfigTest(unittest.TestCase):
	def test_pyproject_table_and_severity_override(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "pyproject.toml", '[tool.docs-qa]\nexclude=["vendored"]\n[tool.docs-qa.rules.SLOP001]\nseverity="warning"\n')
			cfg, path = dq.load_config(root, None)
			assert path is not None
			self.assertEqual(cfg.severity["SLOP001"], "warning")
			self.assertIn("vendored", cfg.excludes)
			self.assertEqual(path.name, "pyproject.toml")

	def test_unknown_key_warns(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, ".docs-qa.toml", 'strict = true\nstirct = true\n')
			cfg, _ = dq.load_config(root, None)
			self.assertTrue(any("stirct" in warning for warning in cfg.warnings))

	def test_disabled_rule_produces_nothing(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nA — b\n")
			doc = dq.parse_document(root / "a.md", root, "# T\n\nA — b\n")
			cfg = dq.Config(excludes=[], enabled={"TY001": False})
			ctx = dq.Context(root, cfg, [], {})
			self.assertFalse(any(f.rule == "TY001" for f in dq.check_doc(doc, ctx)))


class OutputTest(unittest.TestCase):
	def setUp(self):
		self.root = Path("/tmp/docs-qa-root")
		self.finding = dq.Finding("error", "TY001", self.root / "a.md", 3, "em dash, 100%")

	def test_json_shape(self):
		payload = json.loads(dq.render_json([self.finding], self.root, {"files": 1}, 0.1))
		self.assertEqual(payload["summary"]["errors"], 1)
		self.assertEqual(payload["findings"][0]["rule"], "TY001")

	def test_sarif_shape(self):
		payload = json.loads(dq.render_sarif([self.finding], self.root))
		self.assertEqual(payload["version"], "2.1.0")
		self.assertEqual(payload["runs"][0]["results"][0]["ruleId"], "TY001")
		self.assertTrue(payload["runs"][0]["tool"]["driver"]["rules"])

	def test_github_escaping(self):
		line = dq.render_github([self.finding], self.root)
		self.assertIn("::error file=a.md,line=3", line)
		self.assertIn("100%25", line)


class QuietTest(unittest.TestCase):
	def test_quiet_prints_the_summary_and_nothing_else(self):
		with tempfile.TemporaryDirectory() as tmp:
			Path(tmp, "a.md").write_text("no heading", encoding="utf-8")
			done = subprocess.run([sys.executable, str(Path(__file__).parent.parent / "docs_qa.py"),
				"--root", tmp, "--quiet"], capture_output=True, text=True)
		self.assertRegex(done.stdout, r"^docs-qa: \d+ errors, \d+ warnings, 1 files in [\d.]+s\n$")


class BaselineTest(unittest.TestCase):
	def test_baseline_suppresses_and_reports_stale(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			finding = dq.Finding("error", "TY001", root / "a.md", 1, "em dash")
			path = root / ".docs-qa-baseline.json"
			dq.write_baseline([finding], root, path)
			kept, stale = dq.apply_baseline([finding], root, path)
			self.assertEqual(kept, [])
			self.assertEqual(stale, [])
			kept, stale = dq.apply_baseline([], root, path)
			self.assertEqual(len(stale), 1)


class FixTest(unittest.TestCase):
	def test_fix_removes_filler_and_artifacts_but_not_code(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nI hope this helps.\n\nIn order to start, run it.\n\n```\nin order to\n```\n")
			doc = dq.parse_document(root / "a.md", root, (root / "a.md").read_text())
			text, changes = dq.fix_text(doc)
			self.assertGreater(changes, 0)
			self.assertNotIn("I hope this helps", text)
			self.assertIn("To start, run it.", text)
			self.assertIn("in order to", text)
			self.assertTrue(text.endswith("\n"))


class RewriteSlopTest(unittest.TestCase):
	def doc(self, body: str) -> dq.Doc:
		tmp = tempfile.mkdtemp(prefix="docs-qa-rewrite-")
		self.addCleanup(shutil.rmtree, tmp, True)
		root = Path(tmp)
		write(root, "a.md", body)
		return dq.parse_document(root / "a.md", root, body)

	def test_rewrite_replaces_stock_but_not_quotes_or_code(self):
		doc = self.doc('# T\n\nA world-class result, "world-class" by name.\n\n```\nworld-class\n```\n')
		text, _ = dq.fix_text(doc, rewrite_slop=True)
		self.assertIn("excellent result", text)
		self.assertIn('"world-class"', text)
		self.assertIn("```\nworld-class\n```", text)

	def test_fix_without_rewrite_leaves_stock_phrases(self):
		doc = self.doc("# T\n\nA world-class result.\n")
		text, _ = dq.fix_text(doc)
		self.assertIn("world-class", text)

	def test_rewrite_is_idempotent(self):
		doc = self.doc("# T\n\nA world-class, seamless, pivotal result.\n")
		once, _ = dq.fix_text(doc, rewrite_slop=True)
		doc2 = dq.parse_document(doc.path, doc.root, once)
		twice, _ = dq.fix_text(doc2, rewrite_slop=True)
		self.assertEqual(once, twice)


class RemovalSafetyTest(unittest.TestCase):
	def fixed(self, line: str, **kw: Any) -> str:
		tmp = tempfile.mkdtemp(prefix="docs-qa-safe-")
		self.addCleanup(shutil.rmtree, tmp, True)
		root = Path(tmp)
		body = f"# T\n\n{line}\n"
		write(root, "a.md", body)
		text, _ = dq.fix_text(dq.parse_document(root / "a.md", root, body), **kw)
		return text[len("# T\n"):].strip()

	def test_artifact_removal_never_drops_content(self):
		cases = {
			"Certainly! The server listens on port 8080.": "The server listens on port 8080.",
			"The build passed. I hope this helps!": "The build passed.",
			"- Great question! The cache is warm.": "- The cache is warm.",
			"Without further ado, the results follow.": "The results follow.",
			"I hope this helps.": "",
			"Let me know if you have any questions.": "",
		}
		for before, after in cases.items():
			self.assertEqual(self.fixed(before), after, before)

	def test_sentences_that_carry_meaning_survive(self):
		for line in [
			"Great question is the title of chapter two.",
			"Let me know if you need the key; it is in the vault.",
			"Let me know if you do not receive the invoice by Friday.",
			'The bot replies "Certainly! Here you go." to every ticket.',
			"Run `echo certainly!` to test it.",
			"> Certainly! That is what the model said.",
		]:
			self.assertEqual(self.fixed(line), line)

	def test_filler_removal_keeps_capitals(self):
		self.assertEqual(self.fixed("It should be noted that the cache is warm."), "The cache is warm.")
		self.assertEqual(self.fixed("It is important to note that The API fails."), "The API fails.")
		self.assertEqual(self.fixed("It is worth noting that iOS differs."), "iOS differs.")

	def test_serves_as_only_before_an_article(self):
		self.assertEqual(self.fixed("It serves as a proxy."), "It is a proxy.")
		for line in ["The node serves as many as 40 clients.", "As it stands as of today, nothing changed."]:
			self.assertEqual(self.fixed(line), line)

	def test_rewrite_leaves_technical_words_names_and_structure(self):
		for line in [
			"Run the test harness before you elevate privileges.",
			"Join the two names with an underscore.",
			"The pivotal-axis table is cached by Vibrant Labs.",
			"We hired Nestled Ltd and the World-class Team.",
			"| Harness | Cutting-edge |",
			"## A groundbreaking year",
		]:
			self.assertEqual(self.fixed(line, rewrite_slop=True), line)


class SlopSignalTest(unittest.TestCase):
	def rules(self, body: str) -> list[str]:
		with tempfile.TemporaryDirectory() as tmp:
			write(Path(tmp), "a.md", body)
			return [f.rule for f in check(Path(tmp), "a.md")]

	def test_inflating_participle(self):
		self.assertIn("SLOP020", self.rules("# T\n\nThe port opened in 1990, highlighting its role.\n"))
		self.assertNotIn("SLOP020", self.rules("# T\n\nIt returns a handle, allowing you to cancel.\n"))

	def test_underscore_as_a_character_is_not_a_stock_word(self):
		self.assertNotIn("SLOP010", self.rules("# T\n\nNames start with an underscore in this module.\n"))
		self.assertIn("SLOP010", self.rules("# T\n\nThe results underscore the need.\n"))

	def test_link_markup_is_not_prose(self):
		body = ('# T\n\nRead <a href="g.md" class="external-link" target="_blank">the guide</a> first.\n\n'
			"Then read [it](g.md){.external-link target=_blank} again.\n")
		tmp = Path(tempfile.mkdtemp(prefix="docs-qa-markup-"))
		self.addCleanup(shutil.rmtree, tmp, True)
		write(tmp, "a.md", body)
		sentences = " ".join(s for _, s in dq._sentences(dq.parse_document(tmp / "a.md", tmp, body)))
		self.assertIn("the guide", sentences)
		self.assertNotIn("external", sentences)


class CarrierTest(unittest.TestCase):
	def test_tag_and_bidi_are_findings(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\ntext\U000E0041\u202e\n")
			rules = {f.rule for f in check(root, "a.md")}
			self.assertIn("TY011", rules)
			self.assertIn("TY010", rules)

	def test_fix_removes_carriers_and_keeps_emoji(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = "# T\n\nzero\u200bwidth \U000E0041 \u202e and family 👨‍👩‍👧 and ❤️\n"
			write(root, "a.md", body)
			doc = dq.parse_document(root / "a.md", root, body)
			text, _ = dq.fix_text(doc)
			self.assertNotIn("\u200b", text)
			self.assertNotIn("\U000E0041", text)
			self.assertNotIn("\u202e", text)
			self.assertIn("👨‍👩‍👧", text)
			self.assertIn("❤️", text)

	def test_variation_selector_without_emoji_is_reported(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\ntext\ufe0f alone\n")
			self.assertIn("TY012", {f.rule for f in check(root, "a.md")})

	def test_tool_metadata_is_reported_and_stripped(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = "---\ngenerator: chatgpt\ntitle: x\n---\n\n# T\n\n<!-- generated with an AI assistant -->\n"
			write(root, "a.md", body)
			rules = {f.rule for f in check(root, "a.md")}
			self.assertIn("META001", rules)
			self.assertIn("META002", rules)
			doc = dq.parse_document(root / "a.md", root, body)
			text, _ = dq.fix_text(doc, prose=False, carriers=True, metadata=True)
			self.assertNotIn("generator:", text)
			self.assertNotIn("generated with", text)
			self.assertIn("title: x", text)

	def test_metadata_only_leaves_carriers_and_prose(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = "---\ngenerator: chatgpt\n---\n\n# T\n\nIn order to start \u200b run it.\n"
			write(root, "a.md", body)
			doc = dq.parse_document(root / "a.md", root, body)
			text, _ = dq.fix_text(doc, prose=False, carriers=False, metadata=True)
			self.assertNotIn("generator:", text)
			self.assertIn("\u200b", text)
			self.assertIn("In order to", text)

	def test_research_report_is_not_vague_attribution(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nThe research report records the method. Experts report the result.\n")
			findings = [f for f in check(root, "a.md") if f.rule == "SLOP013"]
			self.assertEqual(len(findings), 1)

	def test_mixed_script_word_is_reported(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nA p\u0430ypal name.\n")
			self.assertIn("XSCRIPT001", {f.rule for f in check(root, "a.md")})

	def test_carriers_only_leaves_prose_alone(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = "# T\n\nIn order to start \u200b run it.\n"
			write(root, "a.md", body)
			doc = dq.parse_document(root / "a.md", root, body)
			text, _ = dq.fix_text(doc, prose=False, carriers=True)
			self.assertNotIn("\u200b", text)
			self.assertIn("In order to start", text)


class ConfusableTest(unittest.TestCase):
	def test_uts39_mapping_is_loaded(self):
		self.assertEqual(dq.CONFUSABLES.get("\u0430"), "a")
		self.assertEqual(dq.CONFUSABLES.get("\u0391"), "A")

	def test_mixed_script_word_reports_the_latin_skeleton(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nA p\u0430ypal name.\n")
			findings = [f for f in check(root, "a.md") if f.rule == "XSCRIPT001"]
			self.assertTrue(findings)
			self.assertIn("paypal", findings[0].message)

	def test_accented_latin_is_not_a_confusable(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nA caf\u00e9 in Z\u00fcrich.\n")
			self.assertFalse(any(f.rule.startswith("XSCRIPT") for f in check(root, "a.md")))

	def test_link_text_with_a_homograph_is_reported(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n[ex\u0430mple.com](https://example.org)\n")
			self.assertIn("XSCRIPT002", {f.rule for f in check(root, "a.md")})


class LinkGuardTest(unittest.TestCase):
	def test_private_targets_are_refused(self):
		for url in ("http://127.0.0.1/x", "http://10.0.0.5/", "http://169.254.169.254/", "http://localhost/"):
			ok, _ = dq.url_allowed(url, set())
			self.assertFalse(ok, url)

	def test_explicit_allow_host_wins(self):
		ok, _ = dq.url_allowed("http://localhost/", {"localhost"})
		self.assertTrue(ok)


class SlopTest(unittest.TestCase):
	def test_density_fires_on_slop_and_not_on_technical_prose(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			slop = "# Report\n\n" + ("word " * 110) + "This is a testament. In order to begin, we leverage a seamless workflow. Experts say it matters.\n"
			write(root, "slop.md", slop)
			self.assertIn("SLOP014", {f.rule for f in check(root, "slop.md")})
			human = "# Guide\n\n" + ("The parser records each heading with its line number and anchor. " * 8) + "A link to [the manual](https://example.com) names its target.\n"
			write(root, "human.md", human)
			self.assertNotIn("SLOP014", {f.rule for f in check(root, "human.md")})

	def test_repeated_openings_and_vague_attribution(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = "# T\n\n" + " ".join(["The system is good."] * 8) + " Experts say it works.\n"
			write(root, "a.md", body)
			self.assertIn("SLOP011", {f.rule for f in check(root, "a.md")})
			self.assertIn("SLOP013", {f.rule for f in check(root, "a.md")})

	def test_slop_score_reports_every_marker(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\n" + ("word " * 700) + "A testament to the team.\n")
			self.assertFalse(any(f.rule == "SLOP014" for f in check(root, "a.md")))
			result = subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", str(root),
				"--slop-score", "--format", "json"], capture_output=True, text=True)
			payload = json.loads(result.stdout)
			self.assertIn("SLOP014", {f["rule"] for f in payload["findings"]})


class CalibrateTest(unittest.TestCase):
	def test_calibration_runs_on_jsonl(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			rows = [
				{"label": "slop", "text": "# S\n\n" + ("word " * 130) + "A testament. In order to begin, experts say it works."},
				{"label": "clean", "text": "# C\n\nThe parser records a heading and its anchor for each section. " * 6},
			]
			corpus = root / "corpus.jsonl"
			corpus.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
			result = subprocess.run([sys.executable, str(ROOT / "bench" / "calibrate.py"), str(corpus)],
				capture_output=True, text=True)
			self.assertEqual(result.returncode, 0, result.stderr)
			self.assertIn("SLOP014 density", result.stdout)


class AssetTest(unittest.TestCase):
	def run_cli(self, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
		return subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", str(root), *args],
			capture_output=True, text=True)

	def test_asset_metadata_requires_the_flag(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			(root / "shot.png").write_bytes(b"\x89PNG\r\n\x1a\neXIf\x00\x00caBXpayload")
			write(root, "a.md", "# T\n\n![shot](shot.png)\n")
			plain = json.loads(self.run_cli(root, "--format", "json").stdout)
			self.assertFalse(any(f["rule"].startswith("ASSET") for f in plain["findings"]))
			scanned = json.loads(self.run_cli(root, "--assets", "--format", "json").stdout)
			rules = {f["rule"] for f in scanned["findings"]}
			self.assertIn("ASSET001", rules)
			message = [f["message"] for f in scanned["findings"] if f["rule"] == "ASSET001"][0]
			self.assertIn("C2PA", message)
			self.assertIn("EXIF", message)


class ReviewTest(unittest.TestCase):
	def test_review_prints_paragraphs_and_reader_test(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = ("# T\n\n" + "The parser records each heading and its anchor for the section. " * 4
				+ "\n\nIn order to begin, this is a testament to the team. Experts say it works.\n")
			write(root, "a.md", body)
			result = subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", str(root),
				"--slop-review"], capture_output=True, text=True)
			self.assertIn("Slop review", result.stdout)
			self.assertIn("Reader test", result.stdout)
			self.assertIn("line", result.stdout)
			self.assertIn("testament", result.stdout)

	def test_review_refuses_machine_formats(self):
		result = subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", ".",
			"--slop-review", "--format", "json"], capture_output=True, text=True)
		self.assertEqual(result.returncode, 2)


class StdinTest(unittest.TestCase):
	def run_stdin(self, text: str, *args: str) -> subprocess.CompletedProcess[str]:
		return subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", ".", "--stdin", *args],
			input=text, capture_output=True, text=True)

	def test_stdin_reports_slop_without_file_links(self):
		result = self.run_stdin("# T\n\nThis is a testament. In order to start, experts say it works. [x](missing.md)\n",
			"--format", "json")
		payload = json.loads(result.stdout)
		rules = {f["rule"] for f in payload["findings"]}
		self.assertIn("SLOP001", rules)
		self.assertNotIn("LINK001", rules)

	def test_stdin_refuses_to_edit(self):
		result = self.run_stdin("# T\n\nText.\n", "--fix")
		self.assertEqual(result.returncode, 2)

	def test_density_names_the_worst_paragraph(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			body = ("# T\n\n" + ("word " * 80) + "\n\n" + ("word " * 80)
				+ " This is a testament. In order to begin, experts say it works.\n")
			write(root, "a.md", body)
			findings = [f for f in check(root, "a.md") if f.rule == "SLOP014"]
			self.assertTrue(findings)
			self.assertIn("worst paragraph at line", findings[0].message)


class IntegrationTest(unittest.TestCase):
	def run_cli(self, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
		return subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", str(root), *args],
			capture_output=True, text=True)

	def test_parallel_matches_serial(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			for n in range(4):
				write(root, f"d{n}.md", f"# Doc {n}\n\nA — dash and [dead](missing.md).\n")
			serial = json.loads(self.run_cli(root, "--format", "json", "-j", "1").stdout)
			parallel = json.loads(self.run_cli(root, "--format", "json", "-j", "2").stdout)
			self.assertEqual(serial["findings"], parallel["findings"])

	def test_junit_output(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nA — b\n")
			result = self.run_cli(root, "--format", "junit")
			self.assertIn("<testsuite", result.stdout)
			self.assertIn("<failure type=\"TY001\"", result.stdout)

	def test_changed_checks_only_the_diff(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			self.run_git(root, "init")
			self.run_git(root, "config", "user.email", "test@example.com")
			self.run_git(root, "config", "user.name", "Test")
			write(root, "clean.md", "# Clean\n\nText.\n")
			write(root, "changed.md", "# Changed\n\nText.\n")
			self.run_git(root, "add", ".")
			self.run_git(root, "commit", "-m", "base")
			write(root, "changed.md", "# Changed\n\nA — b\n")
			result = self.run_cli(root, "--changed", "--base", "HEAD", "--format", "json")
			payload = json.loads(result.stdout)
			self.assertEqual(payload["summary"]["files"], 1)
			self.assertEqual(payload["findings"][0]["path"], "changed.md")

	def run_git(self, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
		return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)


class CliTest(unittest.TestCase):
	def run_cli(self, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
		return subprocess.run([sys.executable, str(ROOT / "docs_qa.py"), "--root", str(root), *args],
			capture_output=True, text=True)

	def test_clean_exit_and_json(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# Clean\n\nText.\n")
			result = self.run_cli(root, "--format", "json")
			self.assertEqual(result.returncode, 0, result.stderr)
			self.assertEqual(json.loads(result.stdout)["summary"]["errors"], 0)

	def test_error_exit_and_fix(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nIn order to start, run it. ")
			self.assertEqual(self.run_cli(root).returncode, 1)
			self.run_cli(root, "--fix")
			self.assertEqual(self.run_cli(root).returncode, 0)

	def test_strict_fails_on_warning(self):
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			write(root, "a.md", "# T\n\nTrailing \n")
			self.assertEqual(self.run_cli(root).returncode, 0)
			self.assertEqual(self.run_cli(root, "--strict").returncode, 1)


if __name__ == "__main__":
	unittest.main()
