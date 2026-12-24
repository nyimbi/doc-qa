"""Tool name table. A tool's module is imported when the tool runs."""

from . import TOOLS

TOOLS.update({
	"reader": "model:reader_main",
	"rewrite": "model:rewrite_main",
	"verify": "writing:verify_main",
	"pr": "surfaces:pr_main",
	"learn-voice": "writing:learn_voice_main",
	"learn-edits": "writing:learn_edits_main",
	"label": "trust:label_main",
	"precision": "trust:precision_main",
	"mcp": "serve:mcp_main",
	"lsp": "serve:lsp_main",
	"hook": "serve:hook_main",
})
