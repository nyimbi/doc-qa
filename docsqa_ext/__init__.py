"""Optional docs-qa features. Nothing here is imported unless a feature is asked for."""

from __future__ import annotations

import fnmatch
import importlib
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path
from typing import Any

import docs_qa as dq

# Modules that register checks. A tool-only module is imported when its tool runs.
CHECK_MODULES = ("truth", "reader", "writing", "surfaces")
CODE_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".c", ".h", ".cpp",
	".rb", ".sh", ".toml", ".yml", ".yaml", ".json", ".cfg", ".ini", ".sql", ".swift"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target"}

# tool name -> "module:function"; the function takes argv and returns an exit status
TOOLS: dict[str, str] = {}


class UsageError(Exception):
	pass


@dataclass(frozen=True)
class Check:
	name: str
	rules: dict[str, tuple[str, str]]
	fn: Callable[[Project], list[dq.Finding]]
	bad: Fixture
	good: Fixture
	needs_exec: bool = False


Fixture = dict[str, str] | Callable[[Path], None]
CHECKS: dict[str, Check] = {}


def check(name: str, rules: dict[str, tuple[str, str]], bad: Fixture, good: Fixture,
		needs_exec: bool = False) -> Callable[[CheckFn], CheckFn]:
	"""Register a check. `bad` and `good` are fixtures: {path: text}, or a function that fills a directory."""
	def register(fn: CheckFn) -> CheckFn:
		assert name not in CHECKS, name
		CHECKS[name] = Check(name, rules, fn, bad, good, needs_exec)
		return fn
	return register


def load() -> None:
	for module in CHECK_MODULES:
		try:
			importlib.import_module(f"{__name__}.{module}")
		except ModuleNotFoundError as exc:
			if exc.name != f"{__name__}.{module}":
				raise


class Project:
	"""What the checks share: one parse of the documents and one walk of the repository."""

	def __init__(self, root: Path, cfg: dq.Config, targets: list[Path] | None = None, allow_exec: bool = False):
		self.root = root.resolve()
		self.cfg = cfg
		self.allow_exec = allow_exec
		self.targets = None if targets is None else {path.resolve() for path in targets}
		self.warnings: list[str] = []
		self._commit_times: dict[str, int] = {}

	def table(self, name: str) -> dict[str, Any]:
		value = self.cfg.raw.get(name)
		return value if isinstance(value, dict) else {}

	@cached_property
	def docs(self) -> list[dq.Doc]:
		"""Every Markdown document in the repository, plus targets outside it."""
		files = dq.collect_files(self.root, [self.root], self.cfg.excludes)
		known = {path.resolve() for path in files}
		files += sorted(path for path in (self.targets or ()) if path not in known and path.suffix.lower() == ".md")
		docs: list[dq.Doc] = []
		for path in files:
			try:
				text = path.read_text(encoding="utf-8")
			except (OSError, UnicodeDecodeError):
				continue
			docs.append(dq.parse_document(path.resolve(), self.root, text))
		return docs

	def rel(self, path: Path) -> str:
		return dq.rel_path(path, self.root)

	@cached_property
	def files(self) -> list[Path]:
		out: list[Path] = []
		for directory, names, filenames in os.walk(self.root):
			names[:] = sorted(name for name in names if name not in SKIP_DIRS)
			out += [Path(directory) / name for name in sorted(filenames)]
		return out

	@cached_property
	def code_files(self) -> list[Path]:
		return [path for path in self.files if path.suffix.lower() in CODE_SUFFIXES]

	@cached_property
	def identifiers(self) -> set[str]:
		import re
		word = re.compile(r"[A-Za-z_]\w*")
		out: set[str] = set()
		for path in self.code_files:
			try:
				if path.stat().st_size <= 1_000_000:
					out.update(word.findall(path.read_text(encoding="utf-8", errors="ignore")))
			except OSError:
				continue
		return out

	def git(self, *args: str) -> str | None:
		try:
			result = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True,
				errors="replace")
		except OSError:
			return None
		return result.stdout if result.returncode == 0 else None

	def finding(self, rule_id: str, path: Path, line: int, message: str, col: int = 1):
		return dq.Finding(rule_severity(rule_id), rule_id, path, line, message, col)


# The name a check function has; Project exists by this point, so the alias can be built.
CheckFn = Callable[[Project], list[dq.Finding]]


def rule_severity(rule_id: str) -> str:
	for item in CHECKS.values():
		if rule_id in item.rules:
			return item.rules[rule_id][0]
	return "warning"


def enabled_names(cfg: dq.Config, requested: str | None) -> tuple[list[str], list[str]]:
	"""Names asked for on the command line, and names the config file adds."""
	load()
	explicit = [name.strip() for name in (requested or "").split(",") if name.strip()]
	configured = cfg.raw.get("enable") or []
	if not isinstance(configured, list):
		raise UsageError("config key 'enable' must be a list of check names")
	unknown = [name for name in [*explicit, *map(str, configured)] if name not in CHECKS]
	if unknown:
		raise UsageError(f"unknown check(s): {', '.join(unknown)}; known: {', '.join(sorted(CHECKS))}")
	return explicit, [str(name) for name in configured if name not in explicit]


def apply_checks(project: Project, explicit: list[str], configured: list[str]) -> list[dq.Finding]:
	names = list(explicit)
	blocked = [name for name in explicit if CHECKS[name].needs_exec and not project.allow_exec]
	if blocked:
		raise UsageError(f"--check {','.join(blocked)} runs commands from this repository; "
			"add --allow-exec if you trust it")
	for name in configured:
		if CHECKS[name].needs_exec and not project.allow_exec:
			project.warnings.append(f"check '{name}' is enabled by config but needs --allow-exec; skipped")
		else:
			names.append(name)
	findings: list[dq.Finding] = []
	for name in names:
		findings += CHECKS[name].fn(project)
	return filtered(project, findings)


def filtered(project: Project, findings: list[dq.Finding]) -> list[dq.Finding]:
	"""Apply targets, ignore directives and config overrides, as core rules do."""
	cfg = project.cfg
	docs = {doc.path: doc for doc in project.docs}
	directives: dict[Path, list[dq.IgnoreDirective]] = {}
	out: list[dq.Finding] = []
	for finding in findings:
		path = finding.path.resolve()
		if project.targets is not None and path not in project.targets:
			continue
		if cfg.enabled.get(finding.rule) is False:
			continue
		if any(fnmatch.fnmatch(finding.rule, token) for token in cfg.global_ignores):
			continue
		if path in docs:
			if path not in directives:
				directives[path] = dq.parse_directives(docs[path])
			if dq.directive_suppresses(directives[path], finding.rule, finding.line):
				continue
		severity = cfg.severity.get(finding.rule, finding.severity)
		if severity != finding.severity:
			finding = replace(finding, severity=severity)
		out.append(finding)
	return out


def run_fixture(item: Check, fixture: Fixture) -> list[dq.Finding]:
	with tempfile.TemporaryDirectory() as tmp:
		root = Path(tmp).resolve()
		if callable(fixture):
			fixture(root)
		else:
			for name, text in fixture.items():
				(root / name).parent.mkdir(parents=True, exist_ok=True)
				(root / name).write_text(text, encoding="utf-8")
		cfg, _ = dq.load_config(root, None)
		project = Project(root, cfg, allow_exec=True)
		return item.fn(project)


def canary() -> tuple[list[str], int]:
	"""Each optional rule must fire on its planted defect and stay silent on its clean fixture."""
	load()
	failures: list[str] = []
	count = 0
	for item in CHECKS.values():
		fired = {finding.rule for finding in run_fixture(item, item.bad)}
		quiet = run_fixture(item, item.good)
		for rule_id in item.rules:
			count += 1
			if rule_id not in fired:
				failures.append(f"{rule_id} did not fire on its planted defect")
		if quiet:
			failures.append(f"{item.name}: clean fixture produced {quiet[0].rule} {quiet[0].message}")
	return failures, count


def run_tool(name: str, argv: list[str]) -> int:
	module, _, function = TOOLS[name].partition(":")
	try:
		return getattr(importlib.import_module(f"{__name__}.{module}"), function)(argv)
	except UsageError as exc:
		print(f"docs-qa {name}: {exc}", file=sys.stderr)
		return 2
