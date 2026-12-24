"""Run a command taken from a repository. The sandbox limits damage; it is not a security boundary."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=8)
def sandbox(writable: str) -> tuple[str, ...]:
	"""A command prefix that denies network (and on macOS, writes outside `writable`), or nothing."""
	if sys.platform == "darwin" and shutil.which("sandbox-exec"):
		real = os.path.realpath(writable)
		profile = ('(version 1)(allow default)(deny network*)(deny file-write*)'
			f'(allow file-write* (subpath "{real}") (literal "/dev/null"))')
		prefix = ("sandbox-exec", "-p", profile)
	elif sys.platform.startswith("linux") and shutil.which("unshare"):
		prefix = ("unshare", "-rn")
	else:
		return ()
	probe = subprocess.run([*prefix, "true"], capture_output=True)
	return prefix if probe.returncode == 0 else ()


def run(command: str, cwd: Path, scratch: str, root: Path, timeout: float = 30.0,
		shell: str = "sh") -> tuple[int, str]:
	"""Return (exit status, stdout and stderr). Status 124 is a timeout."""
	env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": scratch, "TMPDIR": scratch,
		"LANG": os.environ.get("LANG", "C.UTF-8"), "REPO": str(root), "PYTHONDONTWRITEBYTECODE": "1"}
	argv = [sys.executable, "-c", command] if shell == "python" else [shutil.which("bash") or "/bin/sh", "-c", command]
	process = subprocess.Popen([*sandbox(scratch), *argv], cwd=cwd, env=env, stdout=subprocess.PIPE,
		stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace", start_new_session=True)
	try:
		output, _ = process.communicate(timeout=timeout)
	except subprocess.TimeoutExpired:
		os.killpg(process.pid, signal.SIGKILL)  # the group this call started
		process.communicate()
		return 124, f"timed out after {timeout:g}s"
	return process.returncode, output
