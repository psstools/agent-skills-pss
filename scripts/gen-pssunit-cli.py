#!/usr/bin/env python3
#****************************************************************************
#* gen-pssunit-cli.py
#*
#* Generate skills/pssunit/reference/cli.md from the snapshot of
#* `pssc help --json` (schema pssc.help/1) in
#* skills/pssunit/reference/pssc-help.json, so the skill's command reference
#* cannot drift from the tool.
#*
#* Usage:
#*   scripts/gen-pssunit-cli.py            # (re)write cli.md
#*   scripts/gen-pssunit-cli.py --check    # exit 1 if cli.md is stale
#*
#* To refresh the snapshot first:
#*   pssc help --json > skills/pssunit/reference/pssc-help.json
#*
#* Output is a pure function of the snapshot: no dates, no environment.
#****************************************************************************
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, "..", "skills", "pssunit", "reference"))
DEFAULT_INPUT = os.path.join(REF, "pssc-help.json")
DEFAULT_OUTPUT = os.path.join(REF, "cli.md")

SCHEMA = "pssc.help/1"


def _cell(text):
    """Make text safe for one Markdown table cell."""
    if text is None:
        return ""
    s = str(text).replace("\r", "").replace("\n", " ")
    s = s.replace("|", "\\|")
    return s.strip()


def _code(text):
    # Only ever used inside table cells / list items: escape the cell divider.
    return "`%s`" % str(text).replace("`", "'").replace("|", "\\|")


def _value(arg):
    """The placeholder an argument takes on the command line ('' for a flag)."""
    kind = arg.get("kind")
    if kind in ("flag", "const", "version", "count"):
        return ""
    nargs = arg.get("nargs")
    if nargs == 0:
        return ""
    if arg.get("choices"):
        base = "{%s}" % ",".join(str(c) for c in arg["choices"])
    elif arg.get("metavar"):
        base = str(arg["metavar"])
    else:
        base = str(arg.get("name", "VALUE")).upper()
    if nargs == "?":
        return "[%s]" % base
    if nargs == "*":
        return "[%s ...]" % base
    if nargs == "+":
        return "%s [%s ...]" % (base, base)
    return base


def _name(arg):
    if arg.get("positional"):
        return _value(arg) or str(arg.get("name"))
    flags = arg.get("flags") or []
    return ", ".join(flags)


def _default(arg):
    if arg.get("positional") or arg.get("kind") in ("flag", "const", "version"):
        return ""
    d = arg.get("default")
    if d is None or d == [] or d is False:
        return ""
    return _code(json.dumps(d) if not isinstance(d, str) else d)


def _usage(cmd, prog):
    parts = [prog] + list(cmd.get("path") or [])
    if cmd.get("commands"):
        parts.append("{%s}" % ",".join(c["name"] for c in cmd["commands"]))
        return " ".join(parts)
    for a in cmd.get("args") or []:
        if a.get("positional"):
            v = _value(a) or a.get("name")
            parts.append(v if a.get("required", True) or v.startswith("[")
                         else "[%s]" % v)
    if any(not a.get("positional") for a in cmd.get("args") or []):
        parts.append("[options]")
    return " ".join(parts)


def _exit_codes(cmd):
    """Exit codes, if the help document carries them (key 'exit_codes' or
    'exit': a {code: meaning} object or a list of {code, meaning})."""
    ec = cmd.get("exit_codes", cmd.get("exit"))
    if not ec:
        return []
    rows = []
    if isinstance(ec, dict):
        for k in sorted(ec, key=lambda x: (len(str(x)), str(x))):
            rows.append((str(k), ec[k]))
    elif isinstance(ec, list):
        for e in ec:
            if isinstance(e, dict):
                rows.append((str(e.get("code")), e.get("meaning", e.get("help", ""))))
    return rows


def _walk(cmd):
    yield cmd
    for sub in cmd.get("commands") or []:
        yield from _walk(sub)


def _anchor(path):
    return "pssc-" + "-".join(path)


def _section(cmd, prog, out):
    path = cmd.get("path") or [cmd["name"]]
    depth = min(2 + len(path) - 1, 4)
    out.append("%s `%s %s`" % ("#" * depth, prog, " ".join(path)))
    out.append("")
    if cmd.get("help"):
        out.append(_cell(cmd["help"]))
        out.append("")
    out.append("```")
    out.append(_usage(cmd, prog))
    out.append("```")
    out.append("")
    subs = cmd.get("commands") or []
    if subs:
        out.append("| subcommand | purpose |")
        out.append("|---|---|")
        for s in subs:
            out.append("| [%s](#%s) | %s |" % (
                _code(s["name"]), _anchor(s.get("path") or [s["name"]]),
                _cell(s.get("help"))))
        out.append("")
    args = cmd.get("args") or []
    if args:
        out.append("| argument | value | default | help |")
        out.append("|---|---|---|---|")
        for a in args:
            name = _name(a)
            val = "" if a.get("positional") else _value(a)
            out.append("| %s | %s | %s | %s |" % (
                _code(name) if name else "",
                _code(val) if val else "",
                _default(a),
                _cell(a.get("help"))))
        out.append("")
    outputs = cmd.get("outputs") or []
    if outputs:
        out.append("Outputs:")
        out.append("")
        out.append("| when | format | schema | schema file |")
        out.append("|---|---|---|---|")
        for o in outputs:
            when = " ".join(o.get("when") or []) or "always"
            out.append("| %s | %s | %s | %s |" % (
                _code(when), _cell(o.get("format")),
                _code(o["schema"]) if o.get("schema") else "",
                _code(o["file"]) if o.get("file") else ""))
        out.append("")
    codes = _exit_codes(cmd)
    if codes:
        out.append("Exit codes:")
        out.append("")
        out.append("| code | meaning |")
        out.append("|---|---|")
        for c, m in codes:
            out.append("| %s | %s |" % (_code(c), _cell(m)))
        out.append("")


def render(doc):
    """Render a pssc.help/1 document as Markdown."""
    if doc.get("schema") != SCHEMA:
        raise ValueError("expected schema %s, got %r" % (SCHEMA, doc.get("schema")))
    prog = doc.get("prog", "pssc")
    out = [
        "<!-- GENERATED by scripts/gen-pssunit-cli.py from pssc-help.json; do not edit. -->",
        "",
        "# `%s` command reference" % prog,
        "",
        "Generated from `%s help --json` (schema `%s`, %s %s). The JSON snapshot "
        "next to this file is the source; regenerate both rather than editing "
        "this page. On a live install, `%s help --json` is the authority." % (
            prog, SCHEMA, prog, doc.get("version", "?"), prog),
        "",
        "## Commands",
        "",
    ]
    for top in doc.get("commands") or []:
        for c in _walk(top):
            path = c.get("path") or [c["name"]]
            out.append("%s- [%s](#%s) -- %s" % (
                "  " * (len(path) - 1), _code(" ".join(path)), _anchor(path),
                _cell(c.get("help"))))
    out.append("")
    gargs = [a for a in doc.get("args") or [] if a.get("kind") != "help"]
    if gargs:
        out.append("Global options: %s." % ", ".join(_code(_name(a)) for a in gargs))
        out.append("")
    codes = _exit_codes(doc)
    if codes:
        out.append("Exit codes:")
        out.append("")
        out.append("| code | meaning |")
        out.append("|---|---|")
        for c, m in codes:
            out.append("| %s | %s |" % (_code(c), _cell(m)))
        out.append("")
    for top in doc.get("commands") or []:
        for c in _walk(top):
            # Explicit anchors, so the index links do not depend on the
            # renderer's slug rules.
            out.append('<a id="%s"></a>' % _anchor(c.get("path") or [c["name"]]))
            out.append("")
            _section(c, prog, out)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate the pssunit skill's cli.md")
    ap.add_argument("--input", default=DEFAULT_INPUT, help="pssc help --json snapshot")
    ap.add_argument("--output", default=DEFAULT_OUTPUT, help="Markdown file to write")
    ap.add_argument("--check", action="store_true",
                    help="do not write; exit 1 if the output is not up to date")
    opts = ap.parse_args(argv)

    with open(opts.input, encoding="utf-8") as f:
        text = render(json.load(f))

    if opts.check:
        try:
            with open(opts.output, encoding="utf-8") as f:
                current = f.read()
        except FileNotFoundError:
            current = None
        if current != text:
            print("%s is stale; run scripts/gen-pssunit-cli.py" % opts.output,
                  file=sys.stderr)
            return 1
        return 0

    with open(opts.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
