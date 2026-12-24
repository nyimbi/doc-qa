"""The config shadowing bug, and the ideas that were narrower than described."""

import contextlib
import io
import json
import os
import subprocess
import unittest

import test_truth
from test_truth import dq, qa

import docsqa_ext
from docsqa_ext import surfaces, writing


class Base(unittest.TestCase):
	setUp, tearDown, write, rules = (getattr(test_truth.Optional, name) for name in ("setUp", "tearDown", "write", "rules"))

	def found(self, *args: str) -> list[tuple[str, str]]:
		result = qa(self.root, "--json", *args)
		return [(f["rule"], f["message"]) for f in json.loads(result.stdout)["findings"]]

	def messages(self, rule: str, *args: str) -> str:
		return "\n".join(message for name, message in self.found(*args) if name == rule)


class ConfigFile(Base):
	def test_pyproject_without_our_table_does_not_hide_the_config_file(self):
		self.write("pyproject.toml", '[project]\nname = "x"\nversion = "1.0.0"\n')
		self.write(".docs-qa.toml", 'ignore = ["TY001"]\n')
		self.write("README.md", "# T\n\nA \u2014 b.\n")
		self.assertNotIn("TY001", self.rules())

	def test_pyproject_table_wins_and_the_other_file_is_mentioned(self):
		self.write("pyproject.toml", '[tool.docs-qa]\nignore = ["TY001"]\n')
		self.write(".docs-qa.toml", 'ignore = []\n')
		self.write("README.md", "# T\n\nA \u2014 b.\n")
		result = qa(self.root)
		self.assertNotIn("TY001", result.stdout)
		self.assertIn(".docs-qa.toml is ignored", result.stdout + result.stderr)


class CliReferences(Base):
	def setUp(self):
		super().setUp()
		self.write("tool.sh", "case \"$1\" in\n"
			"run) echo 'usage: tool run [--fast]';;\n"
			"*) printf 'usage: tool [-v] [--real]\\n\\nCommands:\\n  run    Run it\\n  build  Build it\\n';;\nesac\n")
		self.write(".docs-qa.toml", '[cli.commands]\ntool = "sh tool.sh"\n')

	def cli(self, line: str) -> str:
		self.write("README.md", f"# T\n\n```bash\n{line}\n```\n")
		return self.messages("CLI001", "--check", "cli", "--allow-exec")

	def test_unknown_subcommand(self):
		self.assertIn("vanish", self.cli("tool vanish"))

	def test_unknown_short_flag(self):
		self.assertIn("-Z", self.cli("tool -Z"))

	def test_known_forms_are_silent(self):
		self.assertEqual(self.cli("tool -v --real\ntool run --fast\ntool build\ntool -h"), "")

	def test_program_without_a_command_list_takes_any_argument(self):
		self.write("tool.sh", "echo 'usage: tool [--real] FILE'\n")
		self.assertEqual(self.cli("tool notes"), "")


class ConfigKeys(Base):
	def test_dotted_and_kebab_keys(self):
		self.write("app.toml", "[cache]\nttl-seconds = 1\nmax-line-length = 9\n")
		self.write("README.md", "# T\n\nSet `cache.ttl-seconds` and the `max-line-length` option.\n")
		self.assertEqual(self.messages("REF002", "--check", "refs"), "")
		self.write("README.md", "# T\n\nSet `cache.size-limit` and the `max-file-size` option.\n")
		found = self.messages("REF002", "--check", "refs")
		self.assertIn("cache.size-limit", found)
		self.assertIn("max-file-size", found)

	def test_domains_modules_and_program_names_are_not_keys(self):
		self.write("app.py", "x = 1\n")
		self.write("README.md", "# T\n\nSee `example.com`, `os.path`, `pre-commit` and `v2.0`.\n")
		self.assertEqual(self.messages("REF002", "--check", "refs"), "")


class Versions(Base):
	def test_action_tag_and_repository_url(self):
		self.write("pyproject.toml", '[project]\nname = "docs-qa"\nversion = "2.0.0"\n'
			'[project.urls]\nRepository = "https://github.com/someone/doc-qa"\n')
		self.write("README.md", "# T\n\n```yaml\n- uses: someone/doc-qa@v1.0.0\n```\n")
		self.assertIn("1.0.0", self.messages("VER001", "--check", "versions"))
		self.write("README.md", "# T\n\n```yaml\n- uses: someone/doc-qa@v2.0.0\n- uses: actions/checkout@v4.1.0\n```\n")
		self.assertEqual(self.messages("VER001", "--check", "versions"), "")


class Contradictions(Base):
	def conflicts(self, first: str, second: str) -> str:
		self.write("a.md", f"# A\n\n{first}\n")
		self.write("b.md", f"# B\n\n{second}\n")
		return self.messages("CONF001", "--check", "conflicts")

	def test_ports_and_quantities(self):
		self.assertIn("8080", self.conflicts("The server listens on port 80.", "The server listens on port 8080."))
		self.assertIn("30", self.conflicts("The request timeout is 10 seconds.", "The request timeout is 30 seconds."))
		self.assertTrue(self.conflicts("The collector keeps each batch for 7 days before removal.",
			"The collector keeps each batch for 30 days before removal."))

	def test_different_subjects_and_steps_are_not_conflicts(self):
		self.assertEqual(self.conflicts("The server listens on port 80.", "The proxy listens on port 8080."), "")
		self.assertEqual(self.conflicts("Read the guide in step 1 of the setup.", "Read the guide in step 2 of the setup."), "")


class Expiry(Base):
	def expiry(self, body: str) -> str:
		self.write("README.md", f"# T\n\n{body}\n")
		return self.messages("TIME001", "--check", "expiry")

	def test_needs_both_a_date_and_a_recheck(self):
		self.assertIn("recheck", self.expiry("As of 2026-01-05 this is the latest method."))
		self.assertIn("date", self.expiry("<!-- docs-qa: recheck=2999-01-01 -->\nThis is the latest method."))
		self.assertEqual(self.expiry("<!-- docs-qa: recheck=2999-01-01 -->\nAs of 2026-01-05 this is the latest method."), "")


class Absolutes(Base):
	def absolutes(self, line: str) -> str:
		self.write("README.md", f"# T\n\n{line}\n")
		return self.messages("CLAIM002", "--check", "absolutes")

	def test_all(self):
		self.assertIn("all", self.absolutes("It handles all inputs."))
		self.assertEqual(self.absolutes("It is not a problem at all."), "")

	def test_only_a_test_or_finding_counts_as_evidence(self):
		self.assertTrue(self.absolutes("The `parser` never fails."))
		self.assertTrue(self.absolutes("The parser never fails, see [home](index.html)."))
		self.assertEqual(self.absolutes("The parser never fails (`tests/test_fuzz.py`)."), "")
		self.assertEqual(self.absolutes("The parser never fails (F-12)."), "")


class DocumentRules(Base):
	def rule(self, name: str, body: str) -> str:
		self.write(name, body)
		return self.messages("TYPE002", "--check", "types", str(self.root / name))

	def test_each_type_has_a_rule_of_its_own(self):
		steps = "## Symptoms\n\nSlow.\n\n## Steps\n\n{}\n\n## Verify\n\nQuery.\n\n## Rollback\n\nUndo.\n"
		self.assertIn("command", self.rule("runbooks/a.md", "# A\n\n" + steps.format("Restart it.")))
		self.assertEqual(self.rule("runbooks/a.md", "# A\n\n" + steps.format("1. Restart it.")), "")
		adr = "# D\n\n{}## Context\n\nA.\n\n## Decision\n\nB.\n\n## Consequences\n\nC.\n"
		self.assertIn("status", self.rule("adr/1.md", adr.format("")))
		self.assertEqual(self.rule("adr/1.md", adr.format("Status: accepted\n\n")), "")
		self.assertIn("example", self.rule("api.md", "# API\n\n## Examples\n\nNone.\n"))
		self.assertIn("date", self.rule("report.md", "# R\n\n## Summary\n\nFine.\n"))
		self.assertIn("command", self.rule("README.md", "# T\n\n## Install\n\nAsk someone.\n"))


class ProjectTerms(Base):
	def terms(self, body: str) -> str:
		self.write("a.md", f"# A\n\n{body}\n")
		return self.messages("TERM002", "--check", "terms")

	def test_capitalised_project_term(self):
		self.assertIn("Widget Broker", self.terms("The Widget Broker forwards it."))
		self.assertEqual(self.terms("The Widget Broker is the queue in front of the store."), "")
		self.assertEqual(self.terms("We run the queue (the Widget Broker). The Widget Broker forwards it."), "")

	def test_configured_term(self):
		self.write(".docs-qa.toml", '[terms]\nproject = ["shard map"]\n')
		self.assertIn("shard map", self.terms("Reload the shard map first."))
		self.assertEqual(self.terms("A shard map is the table of owners. Reload the shard map first."), "")


class Glossary(Base):
	def glossary(self, first: str, second: str) -> str:
		self.write("a.md", f"# A\n\n{first}\n")
		self.write("b.md", f"# B\n\n{second}\n")
		return self.messages("GLOSS001", "--check", "glossary")

	def test_spaced_and_common_synonyms_without_configuration(self):
		self.assertIn("data set", self.glossary("The dataset is large. The dataset grows.", "Load the data set."))
		self.assertIn("folder", self.glossary("Open the directory. The directory is new.", "Open the folder."))

	def test_verb_phrases_are_left_alone(self):
		self.assertEqual(self.glossary("The setup is short.", "Set up the tool and log in."), "")

	def test_glossary_file_aliases(self):
		self.write("GLOSSARY.md", "# Glossary\n\nWorker (also called runner): a process.\n")
		self.assertIn("runner", self.glossary("The worker starts.", "The runner stops."))


class AgentFindings(Base):
	def test_span_is_the_phrase_not_the_line(self):
		self.write("README.md", "# T\n\nThis release is a testament to the team.\n")
		item = next(f for f in json.loads(qa(self.root, "--format", "agent").stdout) if f["rule"] == "SLOP001")
		self.assertIn("testament", item["span"])
		self.assertLess(len(item["span"]), 30)
		self.assertEqual(item["text"][item["column"] - 1:item["end_column"] - 1], item["span"])

	def test_every_rule_has_its_own_advice(self):
		docsqa_ext.load()
		ids = set(dq.RULES) | {rule for check in docsqa_ext.CHECKS.values() for rule in check.rules}
		self.assertEqual(sorted(ids - set(writing.ADVICE)), [])
		self.assertEqual(len({why for why, _ in writing.ADVICE.values()}), len(writing.ADVICE))


class HouseVoice(Base):
	LONG = ("This sentence keeps going with another clause and another qualifier so that the reader has to hold all of it "
		"in mind while the writer adds yet more words about the same single point before finally, after a long while, "
		"coming to the end of what there was to say about it. ") * 8

	def test_house_voice_replaces_the_generic_threshold(self):
		for n in range(3):
			self.write(f"house/{n}.md", f"# H{n}\n\n{self.LONG}\n")
		self.write("new.md", f"# N\n\n{self.LONG}\n")
		self.assertIn("SLOP018", self.rules(str(self.root / "new.md")))
		with contextlib.redirect_stdout(io.StringIO()):
			writing.learn_voice_main([str(self.root / "house"), "--root", str(self.root)])
		self.assertNotIn("SLOP018", self.rules("--check", "voice", str(self.root / "new.md")))
		self.assertIn("SLOP018", self.rules(str(self.root / "new.md")))


class LearnEdits(Base):
	def commit(self, body: str, message: str):
		self.write("a.md", body)
		env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
		for args in (["add", "-A"], ["-c", "user.name=p", "-c", "user.email=p@example.invalid", "commit", "-qm", message]):
			subprocess.run(["git", "-C", str(self.root), *args], check=True, env=env, capture_output=True)

	def learn(self, *args: str) -> str:
		with contextlib.redirect_stdout(io.StringIO()) as out:
			writing.learn_edits_main(["--root", str(self.root), "--min", "2", *args])
		return out.getvalue()

	def test_only_what_people_removed_from_agent_drafts(self):
		subprocess.run(["git", "init", "-q", str(self.root)], check=True)
		self.commit("the zebra crossing\n", "human start")
		self.commit("the zebra crossing\nquantum synergy one\nquantum synergy two\n", "draft\n\nGenerated by: agent")
		self.commit("plain crossing\nplain one\nquantum synergy two\n", "edit one")
		self.commit("plain path\nplain one\nplain two\n", "edit two")
		found = self.learn("--agent", "Generated by: agent")
		self.assertIn("quantum synergy", found)
		self.assertNotIn("zebra", found)

	def test_says_so_when_no_agent_commit_is_found(self):
		subprocess.run(["git", "init", "-q", str(self.root)], check=True)
		self.commit("a\n", "one")
		self.assertIn("no agent commits", self.learn())


class OtherSurfaces(Base):
	def test_error_strings_in_other_languages(self):
		for name, line in (("a.js", 'throw new Error("This is a testament to it");'),
				("a.go", 'return errors.New("This is a testament to it")'),
				("a.rs", 'panic!("This is a testament to it");'),
				("a.java", 'throw new IllegalStateException("This is a testament to it");'),
				("a.sh", 'echo "This is a testament to it" >&2'),
				("a.rb", 'raise ArgumentError, "This is a testament to it"')):
			self.write(name, line + "\n")
			with self.subTest(name):
				self.assertIn("testament", " ".join(surfaces.extract(self.root / name).values()))

	def test_pull_request_body(self):
		body = self.write("body.txt", "This change is a testament to the team.\n")
		result = qa(self.root, "pr", "--file", str(body))
		self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
		self.assertIn("SLOP001", result.stdout)
		event = self.write("event.json", json.dumps({"pull_request": {"title": "Fix it", "body": "Plain words."}}))
		result = qa(self.root, "pr", "--event", str(event))
		self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class LinkTargets(Base):
	def test_a_link_destination_is_not_prose(self):
		self.write("README.md", "# T\n\nSee [the guide](docs/latest/always.md#in-order-to) and https://x.org/latest/all.\n")
		self.assertEqual(self.messages("TIME001", "--check", "expiry"), "")
		self.assertEqual(self.messages("CLAIM002", "--check", "absolutes"), "")
		self.assertNotIn("SLOP007", self.rules())

	def test_the_link_text_is_still_prose(self):
		self.write("README.md", "# T\n\nSee [the latest guide](guide.md).\n")
		self.assertIn("TIME001", self.rules("--check", "expiry"))

	def test_a_name_that_wraps_is_not_cut_in_half(self):
		self.write("README.md", "# T\n\nOpen it from the Ruff Language\nServer menu.\n")
		self.assertEqual(self.messages("TERM002", "--check", "terms"), "")


if __name__ == "__main__":
	unittest.main()
