"""Makes a Release of every plugin in the marketplace, under one version (ADR releases). It is not
part of a plugin, so a change to it needs no Release. Run it from anywhere in the repo:

    python3 src/release/release.py    make a Release from the commits since the last one
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Tuple


class Error(Exception):
    """Why a Release wasn't made, or was made only in part."""


@dataclass
class Commit:
    """One commit since the last Release: its short sha and full message."""

    sha: str
    message: str


# The marketplace's manifest, from the repo's root: its plugins, each with the folder it is in.
MARKETPLACE = ".claude-plugin/marketplace.json"

CHANGELOG_HEADER = "# Changelog\n\nThe marketplace's Releases, newest first.\n"

# A Conventional Commits subject: type, optional scope, optional `!`, description.
_SUBJECT = re.compile(r"^(\w+)(?:\(([^)]*)\))?(!)?: (.+)$", re.A)

_BREAKING_FOOTER = re.compile(r"^BREAKING[ -]CHANGE: ", re.M)

# Any Conventional Commits footer's first line: a token, then `: ` or ` #`.
_FOOTER_TOKEN = re.compile(r"^(?:BREAKING CHANGE|[\w-]+)(?:: | #)", re.A)


def _parts(c: Commit) -> List[str]:
    first, _, body = c.message.partition("\n")
    m = _SUBJECT.match(first)
    parts = [m.group(0)] + [g or "" for g in m.groups()] if m else [""] * 5
    if _BREAKING_FOOTER.search(body):
        parts[3] = "!"
    return parts


def _footer(c: Commit) -> str:
    """The text of the commit's `BREAKING CHANGE:` footers, each running to a blank line or the
    next footer, its lines joined into one paragraph; several footers are blank-line apart."""
    _, _, body = c.message.partition("\n")
    footers: List[List[str]] = []
    current: Optional[List[str]] = None
    for line in body.split("\n"):
        m = _BREAKING_FOOTER.match(line)
        if m:
            current = [line[m.end():].strip()]
            footers.append(current)
        elif current is not None and line.strip() and not _FOOTER_TOKEN.match(line):
            current.append(line.strip())
        else:
            current = None
    paragraphs = [" ".join(w for w in f if w) for f in footers]
    return "\n\n".join(p for p in paragraphs if p)


def _breaking(c: Commit) -> bool:
    return _parts(c)[3] == "!"


def _is_feature(c: Commit) -> bool:
    return not _breaking(c) and _parts(c)[1] == "feat"


def _is_fix(c: Commit) -> bool:
    return not _breaking(c) and _parts(c)[1] == "fix"


def next_version(version: str, commits: List[Commit], changed: bool) -> str:
    """The version after `version` for these commits, or "" when the plugin didn't change. Below
    1.0 a breaking change raises the minor, as a feat does; from 1.0 it raises the major; anything
    else raises the patch."""
    if not changed:
        return ""
    fields = version.split(".")
    if len(fields) != 3 or not all(re.fullmatch(r"[+-]?[0-9]+", f) for f in fields):
        raise Error(f'version "{version}" is not major.minor.patch')
    v = [int(f) for f in fields]
    breaking = any(_breaking(c) for c in commits)
    if breaking and v[0] > 0:
        v = [v[0] + 1, 0, 0]
    elif breaking or any(_is_feature(c) for c in commits):
        v = [v[0], v[1] + 1, 0]
    else:
        v[2] += 1
    return "%d.%d.%d" % tuple(v)


def section(version: str, date: str, commits: List[Commit]) -> str:
    """The CHANGELOG section for `version`: its breaking changes, features and fixes, oldest
    first, a breaking change with its `BREAKING CHANGE:` footer's text indented under it."""
    return f"## {version} — {date}\n\n{_body(commits, '###')}"


def sections(version: str, date: str, by_plugin: Dict[str, List[Commit]]) -> str:
    """The CHANGELOG section for `version` of several plugins: a part per plugin with commits, in
    the order given, each with its breaking changes, features and fixes, a breaking change with
    its footer's text under it in every part that lists it; with one plugin, as section has
    it."""
    if len(by_plugin) == 1:
        return section(version, date, next(iter(by_plugin.values())))
    parts = [f"### {name}\n\n{_body(commits, '####')}" for name, commits in by_plugin.items() if commits]
    body = "\n".join(parts) if parts else "No feature changes or fixes.\n"
    return f"## {version} — {date}\n\n{body}"


def _body(commits: List[Commit], level: str) -> str:
    body = ""
    for title, keep in (
        ("Breaking changes", _breaking),
        ("Features", _is_feature),
        ("Fixes", _is_fix),
    ):
        listed = [c for c in commits if keep(c)]
        if not listed:
            continue
        if body:
            body += "\n"
        body += f"{level} {title}\n\n"
        for i, c in enumerate(listed):
            m = _parts(c)
            scope = m[2] + ": " if m[2] else ""
            body += f"- {scope}{m[4]} ({c.sha})\n"
            text = _footer(c) if keep is _breaking else ""
            if text:
                body += "\n" + "\n".join("  " + t if t else "" for t in text.split("\n")) + "\n"
                if i + 1 < len(listed):
                    body += "\n"
    return body or "No feature changes or fixes.\n"


# The headings of a Release's notes whose lines bunderlog/web must describe: what a reader can
# now do, or must do differently. A fix brings the code back to what the site already says.
_SITE_HEADINGS = ("Breaking changes", "Features")


def site_changes(notes: str) -> List[str]:
    """A Release's notes' breaking changes and features, each once as a `- ` line, named after its
    plugins where the notes have several."""
    # Each change once, with the plugins it is in: a breaking feature is under both headings, and
    # a commit to several plugins is in each one's part.
    changes: Dict[str, List[str]] = {}
    plugin, keep = "", False
    for line in notes.splitlines():
        if line.startswith("#"):
            title = line.lstrip("#").strip()
            if title in _SITE_HEADINGS or title == "Fixes":
                keep = title in _SITE_HEADINGS
            else:
                plugin, keep = title, False
        elif keep and line.startswith("- "):
            names = changes.setdefault(line[2:], [])
            if plugin and plugin not in names:
                names.append(plugin)
    return [f"- {', '.join(names)}: {text}" if names else f"- {text}" for text, names in changes.items()]


def release_notes(changelog: str, version: str) -> str:
    """`version`'s section of the CHANGELOG without its `## ` line, as release.yml publishes it."""
    m = re.search(rf"^## {re.escape(version)} .*?\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    return m.group(1) if m else ""


def _git(root: str, *args: str) -> str:
    """What git, run in `root` with `args`, prints, trimmed; an Error when it fails."""
    p = subprocess.run(
        ["git", "-C", root, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    if p.returncode != 0:
        raise Error(f"git {args[0]}: exit status {p.returncode}: {p.stderr.strip()}")
    return p.stdout.strip()


def plugins(root: str) -> Dict[str, str]:
    """The marketplace's plugins in the repo at `root`, each by its name with its folder from the
    root, in the marketplace's order."""
    try:
        with open(os.path.join(root, MARKETPLACE), encoding="utf-8") as f:
            listed = json.load(f).get("plugins", [])
    except (OSError, ValueError) as e:
        raise Error(f"{MARKETPLACE}: {e}") from e
    found = {}
    for p in listed:
        source = p.get("source") if isinstance(p, dict) else None
        if isinstance(source, str) and source.startswith("./"):
            found[p.get("name", source)] = source[2:].rstrip("/")
    if not found:
        raise Error(f"{MARKETPLACE} lists no plugin in this repo")
    return found


def _manifest(folder: str) -> str:
    return folder + "/.claude-plugin/plugin.json"


def version(root: str) -> str:
    """The version every plugin's manifest in the repo at `root` carries; an Error where one has
    none or they differ (ADR releases)."""
    got = {}
    for name, folder in plugins(root).items():
        path = os.path.join(root, _manifest(folder))
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            raise Error(f"{_manifest(folder)}: {e.strerror or e}") from e
        m = re.search(r'"version":\s*"([^"]*)"', text)
        if not m or not m.group(1):
            raise Error(f"{_manifest(folder)} has no version")
        got[name] = m.group(1)
    if len(set(got.values())) > 1:
        raise Error("the plugins' versions differ: " + ", ".join(f"{n} {v}" for n, v in got.items()))
    return next(iter(got.values()))


def _read(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return None


def _commits(root: str, since: str, paths: List[str]) -> List[Commit]:
    """The commits in `since` that change one of `paths`, oldest first."""
    log = _git(root, "log", "--reverse", "--format=%h%x00%B%x1e", since, "--", *paths)
    commits = []
    for entry in log.split("\x1e"):
        sha, _, message = entry.strip().partition("\x00")
        if sha:
            commits.append(Commit(sha, message.strip()))
    return commits


def release(root: str, today: str) -> str:
    """Makes a Release in the repo at `root` from the commits since the last `v*` tag that change a
    plugin: it writes the next version to every plugin's manifest and a section to CHANGELOG.md, commits these and tags the
    commit, signed, for `mise run release` to push with main. It returns the version."""
    try:
        clean = _git(root, "status", "--porcelain") == ""
    except Error:
        clean = False
    if not clean:
        raise Error("commit or stash your changes first")
    current = version(root)
    folders = plugins(root)
    changes = list(folders.values())
    since = "HEAD"
    changed = True
    try:
        tag = _git(root, "describe", "--tags", "--abbrev=0", "--match", "v*")
    except Error:
        tag = ""
    if tag:
        if tag[1:] != current:
            raise Error(f"the last tag is {tag}, but the plugins' manifests say {current}")
        since = tag + "..HEAD"
        changed = _git(root, "diff", "--name-only", tag, "HEAD", "--", *changes) != ""
    by_plugin = {name: _commits(root, since, [folder]) for name, folder in folders.items()}
    commits = _commits(root, since, changes)
    new = next_version(current, commits, changed)
    if not new:
        raise Error(f"nothing to release: {' '.join(changes)} is unchanged since v{current}")

    # Every file is read and checked before any is written, so a failure leaves none half done.
    out = {}
    for folder in folders.values():
        manifest = os.path.join(root, _manifest(folder))
        text = _read(manifest)
        if text is None:
            raise Error(f"open {manifest}: no such file or directory")
        out[manifest] = re.sub(r'("version":\s*")[^"]*"', lambda m: m.group(1) + new + '"', text)
    file = os.path.join(root, "CHANGELOG.md")
    old = _read(file)
    if old is None:
        old = CHANGELOG_HEADER
    entry = "\n" + sections(new, today, by_plugin)
    at = old.find("\n## ")
    changelog = old[:at] + entry + old[at:] if at >= 0 else old + entry
    out[file] = changelog
    for path, text in out.items():
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    _git(root, "add", *(_manifest(folder) for folder in folders.values()), "CHANGELOG.md")
    msg = "chore(release): " + new
    push = f"git push --atomic origin main v{new}"
    if subprocess.run(["git", "-C", root, "commit", "-q", "-m", msg], stdout=sys.stderr).returncode:
        raise Error(
            "the release commit failed: fix what failed, then "
            f'`git commit -m "{msg}" && git tag -s v{new} -m v{new} && {push}`'
        )
    # Signed whatever tag.gpgSign says, as ADR releases has it: -a alone would make an unsigned
    # tag.
    p = subprocess.run(
        ["git", "-C", root, "tag", "-s", "v" + new, "-m", "v" + new],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if p.returncode:
        raise Error(
            f"the release tag failed: fix what failed, then `git tag -s v{new} -m v{new} && "
            f"{push}`: {p.stdout}"
        )
    return new


WORKFLOWS = ".github/workflows"

# A workflow's runs, by its name: each commit's newest, as (status, conclusion), by its full sha.
Runs = Dict[str, Dict[str, Tuple[str, str]]]


def _workflows(root: str) -> Dict[str, Optional[List[str]]]:
    """The workflows in the repo at `root` that run on a push to `main`, each by its name with the
    `paths` its push lists, or None for one with no such list, which runs on every push. A line-by-line
    read of the few keys this repo's files use, as the tool has no YAML parser."""
    found: Dict[str, Optional[List[str]]] = {}
    folder = os.path.join(root, WORKFLOWS)
    for file in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        text = _read(os.path.join(folder, file)) or ""
        name = re.search(r"^name:\s*(.+)$", text, re.M)
        if not name or not re.search(r"^  push:", text, re.M):
            continue
        push = text.split("\n  push:", 1)[1]
        # One run on a tag alone, as the Release workflow does, checks no commit of main. One that
        # runs hathi checks only the commits its push brings, so its newest run tells nothing of
        # an earlier push's: commits_pass checks them all instead.
        if not re.match(r"\n    branches: \[main\]", push) or "hathi check ci" in text:
            continue
        block = re.match(r"(?:\n    (?!paths:)[^\n]*)*\n    paths:\n((?:      [^\n]*\n)*)", push)
        found[name.group(1).strip()] = (
            re.findall(r"^      - '([^']+)'$", block.group(1), re.M) if block else None
        )
    return found


def _glob(pattern: str) -> "re.Pattern[str]":
    out = ""
    for part in re.split(r"(\*\*|\*|\?)", pattern):
        out += {"**": ".*", "*": "[^/]*", "?": "[^/]"}.get(part, re.escape(part))
    return re.compile(out)


def _checks(paths: Optional[List[str]], file: str) -> bool:
    """Whether a workflow whose push lists `paths` runs for a change to `file`: as GitHub reads
    the list, the last pattern the file matches decides, and a `!` one excludes it."""
    if paths is None:
        return True
    hit = False
    for p in paths:
        if _glob(p.lstrip("!")).fullmatch(file):
            hit = not p.startswith("!")
    return hit


def ci_green(root: str, runs: Runs) -> None:
    """An Error unless, for each workflow of the repo at `root`, the newest commit on `main`'s
    first-parent line that it ran on, going back from HEAD, passed, and every commit after it is
    one the workflow ignores (ADR releases). A workflow that ran on none, with nothing it checks
    since the first commit, passes too."""
    log = _git(root, "log", "--first-parent", "--name-only", "--format=%x00%H")
    commits = []
    for entry in log.split("\x00")[1:]:
        sha, _, files = entry.strip().partition("\n")
        commits.append((sha, [f for f in files.split("\n") if f]))
    for name, paths in _workflows(root).items():
        for sha, files in commits:
            run = runs.get(name, {}).get(sha)
            if run:
                status, conclusion = run
                if status != "completed":
                    raise Error(f"{name} is still running on {sha[:7]}: wait for it")
                # A run whose every job was skipped, as on a Release's own commit, passed.
                if conclusion not in ("success", "skipped"):
                    raise Error(f"{name} ended {conclusion} on {sha[:7]}: fix it first")
                break
            if any(_checks(paths, f) for f in files):
                raise Error(f"{name} has no run on {sha[:7]}, which it checks: push main and wait for it")


def commits_pass(root: str) -> None:
    """An Error unless hathi's Checks pass on every commit of the repo at `root` since the last `v*`
    tag, whatever pushes brought them (ADR releases); with no tag, there is no range to check."""
    try:
        tag = _git(root, "describe", "--tags", "--abbrev=0", "--match", "v*")
    except Error:
        return
    try:
        p = subprocess.run(
            ["hathi", "check", "--range", tag + "..HEAD", "--format", "text"],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8",
        )
    except OSError as e:
        raise Error(f"hathi, to check the commits since {tag}: {e}: run it through mise") from e
    if p.returncode != 0:
        raise Error(f"hathi fails commits since {tag}: fix them first\n{p.stdout.strip()}")


def _runs(root: str) -> Runs:
    """The workflows' runs on pushes to `main`, from GitHub through `gh`."""
    p = subprocess.run(
        ["gh", "run", "list", "--branch", "main", "--event", "push", "--limit", "100",
         "--json", "workflowName,headSha,status,conclusion"],
        cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    if p.returncode:
        raise Error(f"gh run list, to check CI first: {p.stderr.strip()}")
    runs: Runs = {}
    for r in json.loads(p.stdout):
        # gh lists the newest first: a commit's newest run decides.
        runs.setdefault(r["workflowName"], {}).setdefault(r["headSha"], (r["status"], r["conclusion"]))
    return runs


def main(args: List[str]) -> int:
    if args:
        print("release: usage: python3 src/release/release.py", file=sys.stderr)
        return 1
    try:
        root = _git(os.getcwd(), "rev-parse", "--show-toplevel")
    except Error as e:
        print(f"release: not in the repo: {e}", file=sys.stderr)
        return 1
    try:
        # A Release goes out from what CI passed (ADR releases): main pushed as it is here.
        _git(root, "fetch", "-q", "origin", "main")
        if _git(root, "rev-parse", "HEAD") != _git(root, "rev-parse", "origin/main"):
            raise Error("main here and on origin differ: push or pull it first, then wait for CI")
        ci_green(root, _runs(root))
        commits_pass(root)
        new = release(root, date.today().isoformat())
    except (Error, OSError) as e:
        print(f"release: {e}", file=sys.stderr)
        return 1
    print(f"released {new}")
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
        changes = site_changes(release_notes(f.read(), new))
    if changes:
        print(f"\nbunderlog/web may not describe these of {new} yet: update the site.")
        print("\n".join(changes))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
