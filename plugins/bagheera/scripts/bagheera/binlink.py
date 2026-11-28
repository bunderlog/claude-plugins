"""The link in the plugin's data folder to the plugin's folder of the version running, which session
start points at it: what the Status line, and the Git hooks an earlier Release wrote, run through, so
their command stays the same from one version to the next (ADR binary, ADR status-line, ADR
git-hooks)."""

from __future__ import annotations

import json
import os
import time
from typing import Optional, Tuple

from bagheera import names

# The folder of the plugin this code is in, its version's: plugins/baloo/ in this repo, a folder
# of Claude Code's plugin cache where it is installed.
PLUGIN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

# How long a session's mark is kept: a week.
KEPT = 7 * 24 * 3600


def point(data: str) -> str:
    """Points the link in `data`, the plugin's data folder, at the plugin's folder of the version
    running, and returns the link's path; but where the link points at a newer Release's folder
    still there, it leaves it: the data folder is every version's, and two sessions running two
    versions, before and after an update, pointed it back and forth at each prompt. The new link
    replaces the old in one step, so a command run meanwhile finds one or the other."""
    if not data:
        raise OSError("CLAUDE_PLUGIN_DATA is not set")
    path = os.path.join(data, names.PLUGIN)
    try:
        target = os.readlink(path)
    except OSError:
        target = ""
    if target == PLUGIN:
        return path
    if target and newer(target):
        return path
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        os.remove(tmp)
    except OSError:
        pass
    os.symlink(PLUGIN, tmp)
    try:
        os.replace(tmp, path)
    except OSError:
        os.remove(tmp)
        raise
    return path


def data_of(script: str) -> str:
    """The plugin's data folder where `script` was run through its link, as the Status line runs
    `<data>/bagheera/scripts/run.py`; "" where it wasn't."""
    link = os.path.dirname(os.path.dirname(os.path.abspath(script)))
    if os.path.basename(link) == names.PLUGIN and os.path.islink(link):
        return os.path.dirname(link)
    return ""


def mark_started(data: str, session: str) -> None:
    """Notes that this version's session start ran for the session `session`, and forgets the
    marks of a week ago."""
    if not data or not session:
        return
    folder = os.path.join(data, "started")
    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        now = time.time()
        for e in os.scandir(folder):
            if now - e.stat().st_mtime > KEPT:
                os.remove(e.path)
        fd = os.open(os.path.join(folder, session), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(PLUGIN + "\n")
    except OSError:
        pass


def started(data: str, session: str) -> bool:
    """Whether this version's session start ran for the session `session`; without a session's
    id, whether the link points here, as before the marks."""
    if not session:
        return os.path.realpath(os.path.join(data, names.PLUGIN)) == PLUGIN
    try:
        with open(os.path.join(data, "started", session), encoding="utf-8") as f:
            return f.read().strip() == PLUGIN
    except (OSError, ValueError):
        return False


def newer(folder: str) -> bool:
    """Whether the plugin at `folder` is a newer Release than the one running."""
    return _older(_version(PLUGIN), _version(folder))


def _version(folder: str) -> Optional[Tuple[int, ...]]:
    """The Release in the manifest of the plugin at `folder`; None where it isn't one."""
    try:
        with open(os.path.join(folder, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            v = json.load(f).get("version")
        return tuple(int(x) for x in v.split("."))
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def _older(a: Optional[Tuple[int, ...]], b: Optional[Tuple[int, ...]]) -> bool:
    return bool(a and b and a < b)
