"""Tool name table. A tool's module is imported when the tool runs."""

from . import TOOLS

TOOLS.update({
	"reader": "model:reader_main",
})
