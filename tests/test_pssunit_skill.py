"""The pssunit skill's CLI reference is generated from a `pssc help --json`
snapshot; these tests keep the snapshot, the generated page and the skill's
command lines consistent with each other and (when pssc is importable) with
the live tool."""
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "pssunit")
SNAPSHOT = os.path.join(SKILL, "reference", "pssc-help.json")
CLI_MD = os.path.join(SKILL, "reference", "cli.md")
SCRIPT = os.path.join(ROOT, "scripts", "gen-pssunit-cli.py")


def _gen():
    spec = importlib.util.spec_from_file_location("gen_pssunit_cli", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _snapshot():
    with open(SNAPSHOT, encoding="utf-8") as f:
        return json.load(f)


def _strip_version(doc):
    doc = dict(doc)
    doc.pop("version", None)
    return doc


def test_cli_md_matches_generator():
    with open(CLI_MD, encoding="utf-8") as f:
        current = f.read()
    assert current == _gen().render(_snapshot()), \
        "cli.md is stale: run scripts/gen-pssunit-cli.py"


def test_generator_is_deterministic():
    gen = _gen()
    doc = _snapshot()
    assert gen.render(doc) == gen.render(json.loads(json.dumps(doc)))


def test_cli_md_covers_the_test_commands():
    with open(CLI_MD, encoding="utf-8") as f:
        text = f.read()
    for cmd in ("test", "dbg", "trace", "cov"):
        assert "## `pssc %s`" % cmd in text, cmd
    for flag in ("--mutate", "--mutate-kinds", "--mutate-max", "--lf", "--changed"):
        assert "`%s" % flag in text, flag


def test_snapshot_matches_live_pssc():
    if importlib.util.find_spec("pssc") is None:
        pytest.skip("pssc is not importable")
    env = dict(os.environ, PSSC_NO_DAEMON="1")
    proc = subprocess.run(
        [sys.executable, "-m", "pssc", "help", "--json"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=120)
    assert proc.returncode == 0, proc.stderr.decode(errors="replace")
    live = json.loads(proc.stdout.decode("utf-8"))
    assert _strip_version(live) == _strip_version(_snapshot()), (
        "reference/pssc-help.json is out of date: "
        "pssc help --json > skills/pssunit/reference/pssc-help.json "
        "&& scripts/gen-pssunit-cli.py")


# ---------------------------------------------------------------------------
# Every pssc command line and --flag the skill shows must exist in the help.
# ---------------------------------------------------------------------------

def _skill_texts():
    paths = [os.path.join(SKILL, "SKILL.md")]
    ex = os.path.join(SKILL, "examples")
    paths += sorted(os.path.join(ex, f) for f in os.listdir(ex) if f.endswith(".md"))
    for p in paths:
        with open(p, encoding="utf-8") as f:
            yield p, f.read()


def _all_flags(doc):
    flags = set()

    def walk(c):
        for a in c.get("args") or []:
            flags.update(a.get("flags") or [])
        for s in c.get("commands") or []:
            walk(s)
    walk(doc)
    return flags


def _command_lines(text):
    """`pssc ...` invocations: shell lines in code blocks and inline code."""
    out = []
    in_block = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_block = not in_block
            continue
        if in_block:
            s = line.strip()
            if s.startswith("$ "):
                s = s[2:]
            for part in s.split(";"):
                part = part.strip()
                if part.startswith("pssc "):
                    out.append(part)
    for m in re.finditer(r"`(pssc [^`]+)`", text):
        out.append(m.group(1))
    return out


def _check_line(doc, line):
    """Return a problem string, or None."""
    line = line.split(" #", 1)[0].split(" -> ", 1)[0].split(" | ", 1)[0]
    try:
        toks = shlex.split(line)
    except ValueError:
        toks = line.split()
    toks = toks[1:]  # drop 'pssc'
    cmd = doc
    path = []
    while toks and cmd.get("commands"):
        names = {c["name"]: c for c in cmd["commands"]}
        # A|B alternatives in prose (`trace why|slice|diff`): check each.
        alts = toks[0].split("|")
        if not all(a in names for a in alts):
            break
        if len(alts) > 1:
            return None
        cmd = names[toks[0]]
        path.append(toks.pop(0))
    if cmd is doc:
        return "unknown command: %s" % line
    flags = set(doc.get("args") and sum((a.get("flags") or [] for a in doc["args"]), []))
    flags.update(sum((a.get("flags") or [] for a in cmd.get("args") or []), []))
    for t in toks:
        if t.startswith("-") and len(t) > 1:
            f = t.split("=", 1)[0]
            if f not in flags:
                return "pssc %s has no %s: %s" % (" ".join(path), f, line)
    return None


def test_skill_commands_exist():
    doc = _snapshot()
    problems = []
    n = 0
    for path, text in _skill_texts():
        for line in _command_lines(text):
            n += 1
            p = _check_line(doc, line)
            if p:
                problems.append("%s: %s" % (os.path.basename(path), p))
    assert n > 10
    assert not problems, "\n".join(problems)


def test_skill_flags_exist():
    known = _all_flags(_snapshot())
    problems = []
    for path, text in _skill_texts():
        for m in re.finditer(r"(?<![\w-])(--[a-z][a-z0-9-]*)", text):
            if m.group(1) not in known:
                problems.append("%s: %s" % (os.path.basename(path), m.group(1)))
    assert not problems, sorted(set(problems))
