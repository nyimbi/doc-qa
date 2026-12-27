"""Idea 29: the core rules as an MCP server, a language server and an agent hook.

None of the three runs commands from a document, and none writes a file.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, BinaryIO
from urllib.parse import unquote, urlparse

import docs_qa as dq


def lint(root: Path, path: Path, text: str) -> list[dq.Finding]:
	cfg, _ = dq.load_config(root, None)
	if dq.is_excluded(dq.rel_path(path, root), cfg.excludes):
		return []
	doc = dq.parse_document(path, root, text)
	ctx = dq.Context(root, cfg, cfg.slop_extra, {})
	ctx.docs[path.resolve()] = doc
	return sorted(dq.check_doc(doc, ctx), key=lambda f: (f.line, f.rule))


def report(findings: list[dq.Finding]) -> str:
	return "\n".join(f"{f.line}:{f.col} {f.severity} {f.rule} {f.message}" for f in findings) or "no findings"


def inside(root: Path, name: str) -> Path:
	path = (root / name).resolve()
	if not path.is_relative_to(root) or path.suffix.lower() != ".md":
		raise ValueError("path must be a .md file under the root")
	return path


# --------------------------------------------------------------------------- MCP

def schema(**properties: str) -> dict[str, Any]:
	return {"type": "object", "properties": {key: {"type": "string", "description": value}
		for key, value in properties.items()}, "required": list(properties)}


MCP_TOOLS = {
	"check_text": ("Check Markdown text before writing it.", schema(text="the Markdown")),
	"check_file": ("Check one Markdown file under the root.", schema(path="path relative to the root")),
	"verify": ("List what a rewrite lost.", schema(old="original text", new="rewritten text")),
}


def call_tool(root: Path, name: str, args: dict[str, Any]) -> str:
	if name == "check_text":
		return report(lint(root, root / "draft.md", str(args["text"])))
	if name == "check_file":
		path = inside(root, str(args["path"]))
		return report(lint(root, path, path.read_text(encoding="utf-8")))
	if name == "verify":
		from .writing import compare
		lost, warnings = compare(str(args["old"]), str(args["new"]))
		return "\n".join([f"error: {item}" for item in lost] + [f"warning: {item}" for item in warnings]) or "nothing lost"
	raise ValueError(f"unknown tool {name}")


def mcp_reply(root: Path, message: dict[str, Any]) -> dict[str, Any] | None:
	if "id" not in message:  # a notification
		return None
	method, params = message.get("method"), message.get("params") or {}
	reply: dict[str, Any] = {"jsonrpc": "2.0", "id": message["id"]}
	if method == "initialize":
		result: dict[str, Any] = {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
			"capabilities": {"tools": {}}, "serverInfo": {"name": "docs-qa", "version": dq.VERSION}}
		reply["result"] = result
	elif method == "ping":
		reply["result"] = dict[str, Any]()
	elif method == "tools/list":
		reply["result"] = {"tools": [{"name": name, "description": text, "inputSchema": shape}
			for name, (text, shape) in MCP_TOOLS.items()]}
	elif method == "tools/call":
		try:
			text, failed = call_tool(root, params.get("name", ""), params.get("arguments") or {}), False
		except (KeyError, ValueError, OSError) as exc:  # UnicodeDecodeError is a ValueError
			text, failed = f"{type(exc).__name__}: {exc}", True
		reply["result"] = {"content": [{"type": "text", "text": text}], "isError": failed}
	else:
		reply["error"] = {"code": -32601, "message": f"unknown method {method}"}
	return reply


def mcp_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa mcp", description="MCP server on stdin and stdout.")
	parser.add_argument("--root", type=Path, default=Path.cwd())
	root = parser.parse_args(argv).root.resolve()
	for line in sys.stdin:
		try:
			message = json.loads(line)
			reply = mcp_reply(root, message)
		except (ValueError, AttributeError, TypeError):
			reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
		if reply:
			print(json.dumps(reply), flush=True)
	return 0


# --------------------------------------------------------------------------- LSP

def frames(stream: BinaryIO) -> Iterator[dict[str, Any]]:
	while True:
		length = 0
		while (header := stream.readline()) not in (b"\r\n", b"\n"):
			if not header:
				return
			name, _, value = header.partition(b":")
			if name.lower() == b"content-length":
				length = int(value)
		yield json.loads(stream.read(length))


def send(stream: BinaryIO, message: dict[str, Any]) -> None:
	body = json.dumps({"jsonrpc": "2.0", **message}).encode()
	stream.write(b"Content-Length: %d\r\n\r\n%s" % (len(body), body))
	stream.flush()


def diagnostics(root: Path, uri: str, text: str) -> list[dict[str, Any]]:
	path = Path(unquote(urlparse(uri).path))
	lines = text.split("\n")
	out: list[dict[str, Any]] = []
	for finding in lint(root, path, text):
		row = max(0, finding.line - 1)
		end = len(lines[row].rstrip("\r")) if row < len(lines) else 0
		out.append({"range": {"start": {"line": row, "character": min(finding.col - 1, end)},
			"end": {"line": row, "character": end}},
			"severity": {"error": 1, "warning": 2}.get(finding.severity, 3), "code": finding.rule,
			"source": "docs-qa", "message": finding.message})
	return out


def lsp_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa lsp", description="Language server on stdin and stdout.")
	parser.add_argument("--root", type=Path, default=Path.cwd())
	parser.add_argument("--stdio", action="store_true", help="accepted for editors that pass it")
	root = parser.parse_args(argv).root.resolve()
	out = sys.stdout.buffer
	stopping = False
	for message in frames(sys.stdin.buffer):
		method, params = message.get("method"), message.get("params") or {}
		if method == "initialize":
			send(out, {"id": message["id"], "result": {"capabilities": {"textDocumentSync": 1}}})
		elif method in ("textDocument/didOpen", "textDocument/didChange"):
			document = params["textDocument"]
			changes = params.get("contentChanges")
			text = changes[-1]["text"] if changes else document.get("text", "")
			send(out, {"method": "textDocument/publishDiagnostics",
				"params": {"uri": document["uri"], "diagnostics": diagnostics(root, document["uri"], text)}})
		elif method == "textDocument/didClose":
			send(out, {"method": "textDocument/publishDiagnostics",
				"params": {"uri": params["textDocument"]["uri"], "diagnostics": []}})
		elif method == "shutdown":
			stopping = True
			send(out, {"id": message["id"], "result": None})
		elif method == "exit":
			return 0 if stopping else 1
		elif "id" in message:
			send(out, {"id": message["id"], "error": {"code": -32601, "message": f"unknown method {method}"}})
	return 0


# --------------------------------------------------------------------------- hook

def hook_main(argv: list[str]) -> int:
	parser = argparse.ArgumentParser(prog="docs-qa hook",
		description="PostToolUse hook for coding agents: reads the event on stdin; exit 2 returns the errors to the agent.")
	parser.add_argument("--root", type=Path, help="default: the event's cwd")
	parser.add_argument("--strict", action="store_true", help="warnings also go back to the agent")
	args = parser.parse_args(argv)
	try:
		event = json.load(sys.stdin)
		path = Path(event["tool_input"]["file_path"])
	except (ValueError, KeyError, TypeError):
		return 0  # not a file edit
	root = (args.root or Path(event.get("cwd") or ".")).resolve()
	path = (root / path).resolve()
	if path.suffix.lower() != ".md" or not path.is_relative_to(root):
		return 0
	try:
		findings = lint(root, path, path.read_text(encoding="utf-8"))
	except (OSError, UnicodeDecodeError):
		return 0
	bad = [f for f in findings if f.severity == "error" or (args.strict and f.severity == "warning")]
	if not bad:
		return 0
	print(f"docs-qa found problems in {path.relative_to(root)}; fix them:\n{report(bad)}", file=sys.stderr)
	return 2
