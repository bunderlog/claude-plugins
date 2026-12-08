"""Setting a repo up for bunderlog's plugins (PRD setup): what its working tree lacks of PRD
project-setup's list, which session start tells of; `needs`, the one list of what a run would fix
there, which doctor, the projects needing attention and setup --others show; and the run that adds
it, which the setup skill makes. Before it writes, a run installs hathi where it needs one, with
mise where it is on the PATH and from hathi's GitHub Release into ~/.local/bin otherwise; it then
writes only files in the repo and its clone's .git/hooks, installs and updates the plugins
the repo turns on with Claude Code's `claude plugin`, and turns the clone's Git hooks on, its only
change to git's config being core.hooksPath where it is unset. It makes no commit."""

from __future__ import annotations

import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

from bagheera import names, settings, statusline, version

MARKETPLACE_SOURCE = {"source": "github", "repo": names.MARKETPLACE_REPO}
PLUGINS = list(names.PROJECT_PLUGINS)
DENY = [
    "Read(**/.env)", "Read(**/.env.local)", "Read(**/.env.*.local)", "Read(**/.env.development)",
    "Read(**/.env.production)", "Read(**/.env.staging)", "Read(**/.env.test)", "Read(**/.envrc)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(**/id_rsa)", "Read(**/id_ed25519)",
    "Read(~/.ssh/id_*)", "Read(~/.aws/credentials)",
]
IGNORED = ["/.about/proposals/", "/.claude/worktrees/"]
HOOKS = ["commit-msg", "pre-commit", "pre-push"]
ADR = ".about/adr/repo-setup.md"
HATHI = ".hathi.yml"
HATHI_PIN = '"github:bunderlog/hathi"'
HATHI_OLDEST = (1, 2, 0)
# How hathi's README installs it, which a run does where hathi is missing or older (PRD setup).
MISE_HATHI = ["mise", "use", "--global", "github:bunderlog/hathi@latest"]
# Where a run gets hathi without mise (PRD setup): the latest GitHub Release in its API, which lists
# its archives, and the page a stop names. goreleaser names each archive hathi_<version>_<os>_<arch>.
RELEASE = "https://api.github.com/repos/bunderlog/hathi/releases/latest"
RELEASES_PAGE = "https://github.com/bunderlog/hathi/releases"
# The systems and architectures hathi's GitHub Releases ship, by what Python's platform calls them;
# Windows is left out, since the Git hooks setup writes are sh.
SYSTEMS = {"Darwin": "darwin", "Linux": "linux"}
ARCHES = {"x86_64": "amd64", "amd64": "amd64", "arm64": "arm64", "aarch64": "arm64"}
LOCAL_BIN = "~/.local/bin"
# How long, in seconds, a command a run makes may take before it counts as failed.
TIMEOUT = 120
# husky's `npm install` fetches every dependency of the project, not one tool, so it gets longer.
NPM_TIMEOUT = 600
COMMITLINT = [
    "commitlint.config.js", "commitlint.config.cjs", "commitlint.config.mjs",
    "commitlint.config.ts", ".commitlintrc", ".commitlintrc.json", ".commitlintrc.yml",
    ".commitlintrc.yaml", ".commitlintrc.js", ".commitlintrc.cjs",
]
READMES = ["README.md", "README", "README.markdown", "readme.md"]
# A pre-commit hook of the project's own that checks for Secrets, where it runs no hathi.
SECRETS_TOOL = re.compile(r"\b(gitleaks|trufflehog|detect-secrets|git-secrets|ggshield)\b")
# The Git hook managers setup doesn't edit, by the file that shows one, and what to say of it.
OTHER_MANAGERS = [
    ("lefthook.yml", "lefthook.yml"), (".lefthook.yml", ".lefthook.yml"),
    ("lefthook.yaml", "lefthook.yaml"), (".pre-commit-config.yaml", "pre-commit's config"),
]


class Stop(Exception):
    """Why a run can't set the repo up; it has written nothing in the repo, and run no command
    but mise's nor written anything but hathi in ~/.local/bin."""


@dataclass
class _Layout:
    """Where the repo's Git hooks live: the folder, from the root, and the command that turns
    them on in a clone, with the core.hooksPath it sets."""

    folder: str
    command: str
    sentence: str
    hooks_path: str

    def on(self, root: str, hooks_path: str) -> bool:
        """Whether git runs the hooks in the committed folder with `hooks_path` as core.hooksPath
        in the clone at `root`: the one the command sets, or the folder itself, which husky 8 sets
        (PRD project-setup). Compared as folders, not as text, since git takes an absolute path to
        the same folder as well."""
        here = os.path.realpath(os.path.join(root, hooks_path))
        return here in (os.path.realpath(os.path.join(root, p))
                        for p in (self.hooks_path, self.folder))


GITHOOKS = _Layout(
    ".githooks", "git config core.hooksPath .githooks",
    "Turn the Git hooks in `.githooks/` on once in each clone: `git config core.hooksPath "
    ".githooks`.",
    ".githooks",
)
HUSKY = _Layout(
    ".husky", "npm install",
    "`npm install` turns the Git hooks in `.husky/` on, through husky.",
    ".husky/_",
)


def _layout(root: str) -> _Layout:
    """Where the repo at `root` keeps its Git hooks; Stop for a manager setup doesn't edit."""
    for file, what in OTHER_MANAGERS:
        if os.path.exists(os.path.join(root, file)):
            raise Stop(f"the repo runs its Git hooks with {what}, which setup doesn't edit: add "
                       "`hathi check <hook>` to it by hand")
    package = _json(os.path.join(root, "package.json"))
    if isinstance(package.get("husky"), dict) and "hooks" in package["husky"]:
        raise Stop("the repo has husky's hooks in package.json, an older husky setup doesn't "
                   "edit: move to husky's .husky/ folder first")
    # A tracked .githooks/ wins over a .husky/ on disk, which may be only husky's untracked
    # runtime, .husky/_, left in a clone after the repo moved off husky.
    tracked = _git(root, "--no-optional-locks", "-C", root, "ls-files", "--", GITHOOKS.folder)
    if not tracked.strip() and os.path.isdir(os.path.join(root, HUSKY.folder)):
        return HUSKY
    return GITHOOKS


@dataclass
class _Item:
    """One item of the list, as doctor names it, whether the repo has it, and what doctor says
    where it doesn't, "" for "<name> is missing"."""

    name: str
    present: bool
    lack: str = ""


def started(root: str) -> bool:
    """Whether the repo at `root` was set up at all: its .claude/settings.json turns baloo on."""
    plugins = _json(os.path.join(root, names.PROJECT_SETTINGS)).get("enabledPlugins")
    return isinstance(plugins, dict) and plugins.get(PLUGINS[0]) is True


def settings_error(root: str) -> str:
    """Why the repo at `root`'s .claude/settings.json can't be read as a JSON object, "" where it
    can or there is none: `started` reads such a file as no settings, a repo not set up."""
    try:
        _json_strict(os.path.join(root, names.PROJECT_SETTINGS))
    except Stop as e:
        return str(e)
    return ""


def turned_on(root: str) -> List[Tuple[str, str]]:
    """For each plugin setting a project up turns on that the repo at `root` turns on in its
    .claude/settings.json, its name and the version Claude Code records as installed for the repo,
    "" where it records none (PRD setup). Nothing where Claude Code records no install at all,
    which says nothing about any plugin."""
    if version.records() is None:
        return []
    try:
        fields = settings.read(os.path.join(root, names.PROJECT_SETTINGS))
    except (OSError, ValueError):
        return []
    on = fields.get("enabledPlugins")
    if not isinstance(on, dict):
        return []
    return [(p, version.installed(root, p)) for p in PLUGINS if on.get(p) is True]


def _old_installs(root: str) -> List[Tuple[str, str, str]]:
    """For each plugin the repo at `root` turns on whose recorded install is older than the
    bagheera installed, its name, that install's version and the bagheera's (PRD setup): the
    bagheera installed stands for the Release the machine has, the three plugins carrying one
    version at each (PRD bagheera); the plugin running is no use, since for these two a stale
    install is the version that runs."""
    release = version.installed(root)
    return [(p, v, release) for p, v in turned_on(root) if version.older(v, release)]


def _hooks_off(root: str) -> str:
    """The command that turns on the Git hooks git tracks in the repo at `root`, in a layout setup
    knows, where this clone hasn't turned them on; "" otherwise (PRD visibility)."""
    for where in (GITHOOKS, HUSKY):
        if _git(root, "--no-optional-locks", "-C", root, "ls-files", "--", where.folder).strip():
            return "" if where.on(root, _git_config(root, "core.hooksPath")) else where.command
    return ""


def missing(root: str) -> List[str]:
    """The items of the list the repo at `root` lacks, by name."""
    return [i.name for i in _items(root) if not i.present]


def _problems(root: str) -> List[str]:
    """What `needs` says of each item of the list the repo at `root` lacks."""
    return [i.lack or f"{i.name} is missing" for i in _items(root) if not i.present]


def needs(root: str) -> List[str]:
    """What a run of setup would fix in the repo at `root`, a sentence each, the one list doctor,
    the projects needing attention and `/bagheera:setup`'s offer of other projects show (PRD
    setup): each item of the list it lacks, only once it is set up, since its owner may have chosen not to; each
    plugin it turns on with no install, or an install older than the Release; and its Git hooks,
    where its clone hasn't turned them on."""
    out = _problems(root) if started(root) else []
    for plugin, there in turned_on(root):
        if not there:
            out.append(f"{plugin} is turned on with no install of it for this project")
    for plugin, there, release in _old_installs(root):
        out.append(f"{plugin} {there} is installed, older than the {release} this machine has")
    if _hooks_off(root):
        out.append("its Git hooks are off in this clone")
    return out


def _items(root: str) -> List[_Item]:
    """Each item of the list that applies to the repo at `root`, and whether it has it."""
    s = _json(os.path.join(root, names.PROJECT_SETTINGS))
    has_hathi = os.path.exists(os.path.join(root, HATHI))
    try:
        where: Optional[_Layout] = _layout(root)
    except Stop:
        where = None
    out = [
        _Item("the bunderlog marketplace in .claude/settings.json", _marketplace(s)),
        _Item("baloo and louie on in .claude/settings.json", _plugins_on(s)),
        _Item("enableWorkflows in .claude/settings.json", s.get("enableWorkflows") is True),
        _Item("the permissions.deny rules on Env files and private keys in .claude/settings.json",
             not [r for r in DENY if r not in _deny(s)]),
        _Item("attribution off in .claude/settings.json",
             s.get("attribution") == {"commit": "", "pr": ""}),
        # An item that is the absence of keys reads as a double negative in "<name> is missing".
        _Item("statusLine and outputStyle left out of .claude/settings.json",
             "statusLine" not in s and "outputStyle" not in s,
             "statusLine or outputStyle in .claude/settings.json, where each person sets their "
             "own"),
    ]
    hathi_format = has_hathi and not _format_off(_read(os.path.join(root, HATHI)))
    fmt = _format_file(root, hathi_format)
    if fmt:
        out.append(_Item(f"the line importing {fmt} in CLAUDE.md",
                        _imports(_read(os.path.join(root, "CLAUDE.md")), fmt)))
    if hathi_format:
        out.append(_Item("the line of hathi's commit rules in CLAUDE.md",
                        _has_rules(_read(os.path.join(root, "CLAUDE.md")))))
        out.append(_Item(".hathi.yml listing conventional-commits' types",
                        _types_listed(_read(os.path.join(root, HATHI)))))
    hooks_ok = False
    if where is None:
        out.append(_Item("Git hooks setup can read", False))
    elif has_hathi:
        paths = {h: os.path.join(root, where.folder, h) for h in HOOKS}
        runs = all(_runs_hathi(_read(p), h) for h, p in paths.items())
        hooks_ok = runs and all(os.access(p, os.X_OK) for p in paths.values())
        out.append(_Item(f"the Git hooks in {where.folder}/ running hathi", hooks_ok,
                         f"the Git hooks in {where.folder}/ aren't executable, so git skips them"
                         if runs else ""))
    else:
        hooks_ok = bool(SECRETS_TOOL.search(_read(os.path.join(root, where.folder, "pre-commit"))))
        out.append(_Item(f"a pre-commit hook in {where.folder}/ that checks for Secrets",
                        hooks_ok))
    if where is not None and hooks_ok:
        doc = _command_file(root)
        out.append(_Item(f"the command that turns the Git hooks on, in {doc}",
                        where.command in _read(os.path.join(root, doc))))
    ignored = _read(os.path.join(root, ".gitignore"))
    for pattern in IGNORED:
        out.append(_Item(f"{pattern} in .gitignore", _ignores(ignored, pattern)))
    mise = os.path.join(root, "mise.toml")
    if has_hathi and os.path.exists(mise):
        pin = _pin(_read(mise))
        out.append(_Item("hathi pinned to an exact version in mise.toml",
                        pin is not None and _exact(pin)))
    out.append(_Item(f"the ADR {ADR} on how this repo is set up",
                    os.path.exists(os.path.join(root, ADR))))
    return out


@dataclass
class Result:
    """What a run wrote and removed, by path from the root, the commands it ran after the writes,
    each that failed with its error, and what is left for the skill and the person."""

    changed: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)
    ran: List[str] = field(default_factory=list)
    failed: List[str] = field(default_factory=list)
    left: List[str] = field(default_factory=list)


def run(root: str, add_hathi: Optional[bool]) -> Result:
    """Sets the repo at `root` up: `add_hathi` says whether to add hathi where the repo has no
    .hathi.yml, and is ignored where it has one. It raises Stop before writing anything where it
    can't; after the writes, a command that fails is a line of the result's `failed`, and the rest
    of the run is still done."""
    has_hathi = os.path.exists(os.path.join(root, HATHI))
    if not has_hathi and add_hathi is None:
        raise Stop("the repo has no .hathi.yml: ask the user whether to add hathi, then run "
                   "setup with --hathi or --no-hathi")
    hathi = has_hathi or bool(add_hathi)
    where = _layout(root)
    current = _json_strict(os.path.join(root, names.PROJECT_SETTINGS))
    hathi_version = ""
    if hathi:
        hathi_version = _hathi_version()
    writes: Dict[str, Optional[str]] = {}
    modes: Dict[str, int] = {}

    def now(rel: str) -> str:
        """The file `rel` as this run leaves it so far."""
        got = writes.get(rel, "")
        return got if rel in writes and got is not None else _read(os.path.join(root, rel))

    def put(rel: str, text: Optional[str], mode: int = 0) -> None:
        path = os.path.join(root, rel)
        if text is None:
            if os.path.lexists(path):
                writes[rel] = None
        elif (text != _read(path) or not os.path.exists(path)
              or (mode and not os.access(path, os.X_OK))):
            writes[rel] = text
            if mode:
                modes[rel] = mode

    # Compared as JSON, not as text, so a settings.json that has every item in an indent of its
    # own isn't rewritten each run (PRD setup).
    wanted = _settings(current, _indent(_read(os.path.join(root, names.PROJECT_SETTINGS))))
    if json.loads(wanted) != current:
        put(names.PROJECT_SETTINGS, wanted)
    # With conventional-commits off, the project keeps a commit format of its own, which neither
    # .hathi.yml nor hathi's rules describe (PRD project-setup).
    hathi_format = hathi and not (has_hathi and _format_off(_read(os.path.join(root, HATHI))))
    fmt = HATHI if hathi_format else _format_file(root, False)
    if fmt:
        text = _import(now("CLAUDE.md"), fmt)
        put("CLAUDE.md", _with_rules(text) if fmt == HATHI else text)
    if hathi:
        if not has_hathi:
            put(HATHI, _hathi_config())
        elif hathi_format and not _types_listed(_read(os.path.join(root, HATHI))):
            put(HATHI, _add_types(_read(os.path.join(root, HATHI))))
        for hook in HOOKS:
            rel = os.path.join(where.folder, hook)
            text = _read(os.path.join(root, rel))
            text = _drop_baloo_lines(text)
            if not text.strip() and where is GITHOOKS:
                text = _hathi(["hooks", "print", hook])
            elif not _runs_hathi(text, hook):
                text = _put_first(text, f'hathi check {hook} "$@" || exit $?')
            put(rel, text, 0o755)
    hooks_ok = hathi or bool(
        SECRETS_TOOL.search(_read(os.path.join(root, where.folder, "pre-commit"))))
    if hooks_ok:
        doc = _command_file(root)
        text = now(doc)
        if where.command not in text:
            put(doc, _add_to_development(text, where.sentence))
    put(".gitignore", _ignore(_read(os.path.join(root, ".gitignore"))))
    mise = os.path.join(root, "mise.toml")
    if hathi and os.path.exists(mise):
        put("mise.toml", _pin_in(_read(mise), hathi_version))
    local = _json(os.path.join(root, names.LOCAL_SETTINGS))
    kept = {k: v for k, v in local.items() if k not in baloo_local(local)}
    if kept != local:
        put(names.LOCAL_SETTINGS, json.dumps(kept, indent=2) + "\n")
    hooks_dir = os.path.join(settings.git_dir(root), "hooks")
    for name in sorted(os.listdir(hooks_dir)) if os.path.isdir(hooks_dir) else []:
        path = os.path.join(hooks_dir, name)
        if os.path.isfile(path) and names.OLD_MARKER in _read(path):
            writes[path] = None

    # A file that can't be written is a line of `failed`, and the rest are still written: a run
    # that stopped there left the files before it changed while saying it wrote nothing.
    rel = {r: os.path.relpath(os.path.join(root, r), root) for r in writes}
    done: Dict[str, Optional[str]] = {}
    failed: List[str] = []
    for r, text in writes.items():
        path = os.path.join(root, r)
        try:
            if text is None:
                os.remove(path)
            else:
                os.makedirs(os.path.dirname(path) or root, exist_ok=True)
                _write(path, text)
                if r in modes:
                    os.chmod(path, modes[r])
        except OSError as e:
            failed.append(f"{'remove' if text is None else 'write'} {rel[r]}: {e.strerror or e}")
            continue
        done[r] = text
    result = Result(changed=sorted(rel[r] for r, t in done.items() if t is not None),
                    removed=sorted(rel[r] for r, t in done.items() if t is None), failed=failed)
    if not os.path.exists(os.path.join(root, ADR)):
        result.left.append(
            f"write {ADR}: whether the repo runs hathi, what checks Secrets, and what an earlier "
            "baloo left that this run removed")
    project = os.path.join(root, names.PROJECT_SETTINGS)
    for args in _plugin_commands(root):
        kept = _read(project)
        _record(result, " ".join(args), _command(root, args, TIMEOUT))
        # An install at project scope rewrites .claude/settings.json with its keys reordered,
        # though the plugin is already on there: put the committed text back, so the run leaves
        # no diff the person has to read (PRD setup).
        if _read(project) != kept and _json(project) == json.loads(kept):
            _write(project, kept)
    if hooks_ok:
        _hooks_on(root, where, result)
    return result


def _plugin_commands(root: str) -> List[List[str]]:
    """The `claude plugin` command for each plugin the repo at `root` turns on with no install of it
    for the repo, or with one older than the bagheera installed, as doctor names them (PRD
    setup): an install at project scope, run in the repo, or an update at the install's scope."""
    release = version.installed(root)
    out = []
    for plugin, there in turned_on(root):
        if not there:
            out.append(["claude", "plugin", "install", plugin, "--scope", "project"])
        elif version.older(there, release):
            out.append(["claude", "plugin", "update", plugin, "--scope",
                        version.install(root, plugin)[1]])
    return out


def _hooks_on(root: str, where: _Layout, result: Result) -> None:
    """Turns the Git hooks in `where` on in the clone at `root` with the command the README gives,
    where its core.hooksPath is unset; one set to something else is the person's, and stays."""
    now = _git_config(root, "core.hooksPath")
    if where.on(root, now):
        return
    if now:
        result.failed.append(
            f"{where.command}: core.hooksPath is {now} in this clone, not {where.hooks_path}, so "
            f"git doesn't run the Git hooks in {where.folder}/; setup leaves it as it is")
        return
    args = where.command.split()
    error = _command(root, args, NPM_TIMEOUT if where is HUSKY else TIMEOUT)
    if not error and not where.on(root, _git_config(root, "core.hooksPath")):
        error = (f"core.hooksPath isn't {where.hooks_path} after it, so husky didn't turn the Git "
                 "hooks on")
    _record(result, where.command, error)


def _record(result: Result, command: str, error: str) -> None:
    if error:
        result.failed.append(f"{command}: {error}")
    else:
        result.ran.append(command)


def _command(root: str, args: List[str], timeout: int) -> str:
    """Runs `args` in the repo at `root`; what went wrong, in a line, or "" where it exited 0."""
    try:
        p = subprocess.run(args, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True, timeout=timeout)
    except FileNotFoundError:
        return f"{args[0]} isn't on the PATH"
    except subprocess.TimeoutExpired:
        return f"no end after {timeout} s"
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)
    if p.returncode == 0:
        return ""
    return _error(p.stderr, p.stdout, p.returncode)


def _error(stderr: str, stdout: str, code: int) -> str:
    """A command's error in one line: its stderr's lines, else its stdout's, else its exit code."""
    lines = [line.strip() for line in (stderr.strip() or stdout).splitlines() if line.strip()]
    text = "; ".join(lines) or f"exit {code}"
    return text if len(text) <= 300 else text[:297] + "..."


def baloo_local(local: Dict[str, Any]) -> List[str]:
    """The keys of the clone's settings.local.json `local` an earlier baloo wrote: its statusLine
    and the outputStyle it picked."""
    found = []
    if statusline.ours(local.get("statusLine")):
        found.append("statusLine")
    style = local.get("outputStyle")
    if isinstance(style, str) and style.startswith(names.OLD_MARKER.split()[-1] + ":"):
        found.append("outputStyle")
    return found


def _indent(text: str) -> Union[int, str]:
    """The indent of the JSON `text`, 2 where it has none."""
    m = re.search(r'^([ \t]+)["}\]]', text, re.M)
    return m.group(1) if m else 2


def _settings(s: Dict[str, Any], indent: Union[int, str] = 2) -> str:
    """The project's settings `s` with the list's: the marketplace, baloo and louie on, Workflows
    on, the deny rules, attribution off, and no statusLine or outputStyle; the rest as it was, in
    the indent `indent`."""
    s = dict(s)
    markets = dict(s.get("extraKnownMarketplaces") or {})
    if not _marketplace(s):
        markets[names.MARKETPLACE] = {"source": dict(MARKETPLACE_SOURCE)}
    s["extraKnownMarketplaces"] = markets
    plugins = dict(s.get("enabledPlugins") or {})
    for p in PLUGINS:
        plugins[p] = True
    s["enabledPlugins"] = plugins
    s["enableWorkflows"] = True
    permissions = dict(s.get("permissions") or {})
    deny = list(permissions.get("deny") or [])
    permissions["deny"] = deny + [r for r in DENY if r not in deny]
    s["permissions"] = permissions
    s["attribution"] = {"commit": "", "pr": ""}
    s.pop("statusLine", None)
    s.pop("outputStyle", None)
    return json.dumps(s, indent=indent, ensure_ascii=False) + "\n"


def _marketplace(s: Dict[str, Any]) -> bool:
    markets = s.get("extraKnownMarketplaces")
    if not isinstance(markets, dict) or not isinstance(markets.get(names.MARKETPLACE), dict):
        return False
    return markets[names.MARKETPLACE].get("source") == MARKETPLACE_SOURCE


def _plugins_on(s: Dict[str, Any]) -> bool:
    plugins = s.get("enabledPlugins")
    return isinstance(plugins, dict) and all(plugins.get(p) is True for p in PLUGINS)


def _deny(s: Dict[str, Any]) -> List[str]:
    permissions = s.get("permissions")
    deny = permissions.get("deny") if isinstance(permissions, dict) else None
    return deny if isinstance(deny, list) else []


def _format_file(root: str, has_hathi: bool) -> str:
    """The file setting the repo's commit format, which CLAUDE.md imports: .hathi.yml, else the
    project's commitlint config, else ""."""
    if has_hathi:
        return HATHI
    for name in COMMITLINT:
        if os.path.exists(os.path.join(root, name)):
            return name
    return ""


def _imports(text: str, fmt: str) -> bool:
    return re.search(r"(^|\s)@" + re.escape(fmt) + r"(?=[\s.,;:)]|$)", text) is not None


def _import(text: str, fmt: str) -> str:
    """CLAUDE.md's `text` with a line importing the format file `fmt`, unless it has one."""
    if _imports(text, fmt):
        return text
    line = f"Commit messages follow `{fmt}`, which the Git hooks check: @{fmt}\n"
    if not text:
        return "# CLAUDE.md\n\n" + line
    return text + ("" if text.endswith("\n") else "\n") + "\n" + line


# The rules of hathi's format that .hathi.yml doesn't show, as Claude reads only what CLAUDE.md
# imports: in the 30 days to 2026-12-05, 28 of conventional-commits' 35 failures on Claude's
# commits broke one of them (PRD project-setup).
RULES = ("A commit message's description starts in lowercase and ends without a period, a blank\n"
         "line comes before its body, and every line, the body's too, keeps within `.hathi.yml`'s\n"
         "`max-length`, 100 where it sets none.\n")


def _has_rules(text: str) -> bool:
    """Whether CLAUDE.md's `text` has hathi's rules, wrapped anyhow: setup first wrote them on one
    line, and a person may rewrap them."""
    return " ".join(RULES.split()) in " ".join(text.split())


def _with_rules(text: str) -> str:
    """CLAUDE.md's `text` with the paragraph of hathi's rules, unless it has one."""
    if _has_rules(text):
        return text
    return text + ("" if text.endswith("\n") else "\n") + "\n" + RULES


def _format_off(text: str) -> bool:
    """Whether .hathi.yml's `text` turns conventional-commits off, as `false` does."""
    return re.search(r"^conventional-commits:[ \t]*false[ \t]*(#.*)?$", text, re.M) is not None


def _types_listed(text: str) -> bool:
    """Whether .hathi.yml's `text` lists conventional-commits' types."""
    block = re.search(r"^conventional-commits:\s*\n((?:[ \t]+.*\n?|\s*\n)*)", text, re.M)
    return block is not None and re.search(r"^[ \t]+types:\s*\[", block.group(1), re.M) is not None


def _default_types() -> str:
    """The types line hathi's defaults list, such as `types: [feat, fix]`."""
    m = re.search(r"^[ \t]+(types:\s*\[[^\]]*\])", _hathi(["config", "--default"]), re.M)
    if not m:
        raise Stop("hathi config --default lists no conventional-commits types")
    return m.group(1)


def _hathi_config() -> str:
    return (
        "# yaml-language-server: $schema=https://raw.githubusercontent.com/bunderlog/hathi/main/"
        "schema.json\n#\n# hathi's settings for this repo: the commit types in full, so Claude "
        "reads the format here\n# through CLAUDE.md; every other Check is on with its defaults.\n"
        f"\nconventional-commits:\n  {_default_types()}\n"
    )


def _add_types(text: str) -> str:
    """.hathi.yml's `text` with the default types; Stop where it has the key without them."""
    if re.search(r"^conventional-commits:", text, re.M):
        raise Stop(".hathi.yml has conventional-commits without its types: list them there by hand")
    return text + ("" if text.endswith("\n") or not text else "\n") + (
        f"\nconventional-commits:\n  {_default_types()}\n")


def _runs_hathi(text: str, hook: str) -> bool:
    """Whether the Git hook script `text` runs `hathi check <hook>` on a line of its own. Where
    in the hook is the project's choice: a `pre-push` that runs its own checks first and then
    `exec hathi check pre-push "$@"` counts, and putting hathi first there too would run it
    twice, the second run finding no pushed refs left on stdin (PRD setup)."""
    return re.search(r"^\s*(exec\s+)?hathi\s+check\s+" + re.escape(hook) + r"\b", text,
                     re.M) is not None


def _put_first(text: str, line: str) -> str:
    """The Git hook script `text` with `line` first, after its #! line."""
    lines = text.splitlines(keepends=True)
    at = 1 if lines and lines[0].startswith("#!") else 0
    return "".join(lines[:at] + [line + "\n"] + lines[at:])


def _drop_baloo_lines(text: str) -> str:
    return "".join(
        line for line in text.splitlines(keepends=True) if names.OLD_MARKER not in line)


def _command_file(root: str) -> str:
    """The file that gives the command turning the Git hooks on: the README, else CLAUDE.md."""
    for name in READMES:
        if os.path.exists(os.path.join(root, name)):
            return name
    return "CLAUDE.md"


def _add_to_development(text: str, sentence: str) -> str:
    """`text` with `sentence` at the end of its `## Development` section, the section added at
    the end where there is none."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines)
                  if re.match(r"##\s+Development\s*$", line)), None)
    if start is None:
        if text and not text.endswith("\n"):
            text += "\n"
        return text + ("\n" if text else "") + f"## Development\n\n{sentence}\n"
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"#{1,2}\s", lines[i])),
               len(lines))
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    if lines[end - 1] and not lines[end - 1].endswith("\n"):
        lines[end - 1] += "\n"
    rest = lines[end:]
    tail = ["\n"] if rest and rest[0].strip() else []
    return "".join(lines[:end] + ["\n", sentence + "\n"] + tail + rest)


def _ignores(text: str, pattern: str) -> bool:
    want = pattern.strip("/")
    return any(line.strip().strip("/") == want for line in text.splitlines())


def _ignore(text: str) -> str:
    for pattern in IGNORED:
        if not _ignores(text, pattern):
            text += ("" if text.endswith("\n") or not text else "\n") + pattern + "\n"
    return text


_PIN = re.compile(r'^(\s*' + re.escape(HATHI_PIN) + r'\s*=\s*)"([^"]*)"', re.M)


def _pin(text: str) -> Optional[str]:
    m = _PIN.search(text)
    return m.group(2) if m else None


def _exact(version: str) -> bool:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    return m is not None and tuple(int(x) for x in m.groups()) >= HATHI_OLDEST


def _pin_in(text: str, version: str) -> str:
    """mise.toml's `text` with hathi pinned to `version`, unless it pins an exact one already."""
    pin = _pin(text)
    if pin is not None:
        return text if _exact(pin) else _PIN.sub(lambda m: f'{m.group(1)}"{version}"', text)
    line = f'{HATHI_PIN} = "{version}"\n'
    m = re.search(r"^\[tools\][ \t]*\n", text, re.M)
    if m:
        return text[: m.end()] + line + text[m.end():]
    return text + ("" if text.endswith("\n") or not text else "\n") + "\n[tools]\n" + line


def _hathi_version() -> str:
    """The installed hathi's version, 1.2.0 or later: where hathi is missing or older, the latest
    installed first, with mise where it is on the PATH, else from hathi's GitHub Release (PRD
    setup); Stop where that fails, or where the hathi on the PATH still isn't usable."""
    found, what = _usable_hathi()
    if found:
        return found
    if shutil.which("mise"):
        done = _mise_hathi(what)
        where = ("mise's shims", "such as with "
                 "`ln -s ~/.local/share/mise/shims/hathi ~/.local/bin/hathi`")
    else:
        done = _download_hathi(what)
        where = (LOCAL_BIN, "such as by adding it to PATH in your shell's environment file")
    found, what = _usable_hathi()
    if found:
        return found
    first = shutil.which("hathi")
    if first:
        raise Stop(f"{done}, but {what}, at {first}, which comes first on the PATH: remove it or "
                   "put the new one before it, then run setup again")
    # A shell profile's activation reaches only login or interactive shells, not the ones Git
    # hooks and editors run, so the PATH every shell gets is what counts.
    raise Stop(f"{done}, but {what}: put {where[0]} on the PATH of every shell, the non-login ones "
               f"Git hooks run in too, {where[1]}; check it with `bash -c 'command -v hathi'`, "
               "then run setup again")


def _mise_hathi(what: str) -> str:
    """Installs the latest hathi with mise, and says what it ran; Stop where mise fails."""
    command = " ".join(MISE_HATHI[:3]) + f' "{MISE_HATHI[3]}"'
    try:
        p = subprocess.run(MISE_HATHI, cwd=os.path.expanduser("~"), stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        raise Stop(f"{what}, and {command} failed: {e}: install hathi with mise, then run setup "
                   "again") from None
    if p.returncode != 0:
        raise Stop(f"{what}, and {command} failed: {_error(p.stderr, p.stdout, p.returncode)}: "
                   "install hathi with mise, then run setup again")
    return f"{command} ran"


def _download_hathi(what: str) -> str:
    """Puts the hathi of its latest GitHub Release, checked against the GitHub Release's SHA256SUMS, in
    ~/.local/bin, and says where; Stop, with ~/.local/bin as it was, where it can't."""
    def stop(why: str) -> Stop:
        return Stop(f"{what}, and mise isn't on the PATH, so setup downloads hathi, but {why}: "
                    f"install hathi from {RELEASES_PAGE}, then run setup again")

    system, arch = SYSTEMS.get(platform.system(), ""), ARCHES.get(platform.machine().lower(), "")
    try:
        release = json.loads(_fetch(RELEASE))
        tag = release["tag_name"]
        assets = {a["name"]: a["browser_download_url"] for a in release["assets"]}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise stop(f"its latest GitHub Release can't be read: {e}") from None
    name = f"hathi_{tag[1:] if tag.startswith('v') else tag}_{system}_{arch}.tar.gz"
    if not system or not arch or name not in assets or "SHA256SUMS" not in assets:
        raise stop(f"its GitHub Release {tag} has no archive for {platform.system()} "
                   f"{platform.machine()}")
    try:
        archive = _fetch(assets[name])
        sums = _fetch(assets["SHA256SUMS"]).decode("utf-8", "replace")
    except OSError as e:
        raise stop(f"{name} can't be downloaded: {e}") from None
    digest = hashlib.sha256(archive).hexdigest()
    if not any(line.split() == [digest, name] for line in sums.splitlines()):
        raise stop(f"{name} doesn't match its GitHub Release's SHA256SUMS")
    try:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            member = tar.getmember("hathi")
            binary = tar.extractfile(member).read() if member.isfile() else None
    except (KeyError, OSError, tarfile.TarError) as e:
        raise stop(f"{name} holds no hathi: {e}") from None
    if binary is None:
        raise stop(f"{name} holds no hathi")
    folder = os.path.expanduser(LOCAL_BIN)
    try:
        os.makedirs(folder, exist_ok=True)
        # Written beside it and renamed over it, so a failed write never leaves a broken hathi.
        fd, tmp = tempfile.mkstemp(dir=folder, prefix=".hathi-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(binary)
            os.chmod(tmp, 0o755)
            os.replace(tmp, os.path.join(folder, "hathi"))
        except BaseException:
            os.remove(tmp)
            raise
    except OSError as e:
        raise stop(f"it can't be written to {LOCAL_BIN}: {e}") from None
    return f"hathi {tag} was put in {LOCAL_BIN}"


def _fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
        return r.read()


def _usable_hathi() -> Tuple[str, str]:
    """The version of the hathi on the PATH where it is 1.2.0 or later, and "" with why not
    otherwise."""
    if not shutil.which("hathi"):
        return "", "hathi isn't on the PATH"
    try:
        out = _hathi(["version"]).strip()
    except Stop as e:
        return "", str(e)
    m = re.fullmatch(r"v?(\d+\.\d+\.\d+)", out)
    if not m or not _exact(m.group(1)):
        return "", f"hathi {out} is older than 1.2.0"
    return m.group(1), ""


def _hathi(args: List[str]) -> str:
    try:
        p = subprocess.run(["hathi", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        raise Stop(f"hathi {' '.join(args)}: {e}") from None
    if p.returncode != 0:
        raise Stop(f"hathi {' '.join(args)}: {p.stderr.strip() or 'exit ' + str(p.returncode)}")
    return p.stdout


def _git_config(root: str, key: str) -> str:
    return _git(root, "-C", root, "config", "--get", key).strip()


def _git(root: str, *args: str) -> str:
    """What git prints for `args`; "" where git isn't on the PATH or doesn't end, which doctor
    names itself, rather than fail on (ADR doctor)."""
    try:
        p = subprocess.run(["git", *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           text=True, errors="replace", timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return ""
    return p.stdout


# A file that isn't UTF-8 is read and written back with its other bytes as they were, so setup
# adds to it as to any other; read as "", it was written over, its content lost (PRD setup).
_BYTES = "surrogateescape"


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors=_BYTES) as f:
            return f.read()
    except OSError:
        return ""


def _write(path: str, text: str) -> None:
    """Writes `text`, read with its line endings made \\n, to the file at `path`, with CRLF where
    the file has them, so the lines setup adds don't turn a CRLF file to LF (PRD setup)."""
    try:
        with open(path, encoding="utf-8", errors=_BYTES, newline="") as f:
            crlf = "\r\n" in f.read()
    except OSError:
        crlf = False
    with open(path, "w", encoding="utf-8", errors=_BYTES, newline="\r\n" if crlf else "\n") as f:
        f.write(text)


def _json(path: str) -> Dict[str, Any]:
    """The JSON object in the file at `path`; {} where it isn't one."""
    try:
        return _json_strict(path)
    except Stop:
        return {}


def _json_strict(path: str) -> Dict[str, Any]:
    text = _read(path)
    if not text.strip():
        return {}
    try:
        value = json.loads(text)
    except ValueError as e:
        raise Stop(f"{path} isn't valid JSON: {e}") from None
    if not isinstance(value, dict):
        raise Stop(f"{path}: not a JSON object")
    return value
