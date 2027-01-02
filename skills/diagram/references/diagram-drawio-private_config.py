#!/usr/bin/env python3
"""Resolve optional user-specific settings without storing them in the repository.

Configuration is a JSON file at ~/.config/diagram-drawio/config:
  {"values": {"GITHUB_OWNER": "your-account"}, "documents": {}}
The environment variable DIAGRAM_DRAWIO_CONFIG selects another configuration file.
DIAGRAM_DRAWIO_<KEY> overrides one value.

Usage:
  python3 private_config.py [file]       Print a skill document with local settings.
  python3 private_config.py --get KEY    Print one configured value.
"""
from __future__ import annotations

import json
import os
import re
import sys

SKILL = "diagram-drawio"
VARIANT = "b-1f29064d"
PREFIX = "DIAGRAM_DRAWIO"
ROOT = os.path.dirname(os.path.realpath(__file__))


def config_path():
    override = os.environ.get(PREFIX + "_CONFIG")
    if override:
        return os.path.expanduser(override)
    return os.path.join(os.path.expanduser("~"), ".config", SKILL, "config")


def load():
    path = config_path()
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise RuntimeError("Cannot read private skill configuration %s: %s" % (path, exc)) from exc
    if not isinstance(data, dict):
        raise RuntimeError("Private skill configuration must be a JSON object: " + path)
    return data


def get(key, default=None, data=None):
    env = PREFIX + "_" + key
    if env in os.environ:
        return os.environ[env]
    if data is None:
        data = load()
    values = data.get("values", {})
    return values.get(key, default)


def template(text, default):
    """Substitute <KEY> placeholders, returning default if any value is missing."""
    data = load()
    missing = False

    def replace(match):
        nonlocal missing
        value = get(match.group(1), data=data)
        if value is None:
            missing = True
            return match.group(0)
        return str(value)

    result = re.sub(r"<([A-Z][A-Z0-9_]*)>", replace, text)
    return default if missing else result


def join(key, suffix, default):
    value = get(key)
    if value is None or value == "":
        return default
    value = os.path.expanduser(str(value))
    return os.path.join(value, suffix) if suffix else value


def render(text, relative):
    data = load()
    documents = data.get("documents", {})
    variants = data.get("variants", {})
    if VARIANT in variants:
        documents = variants[VARIANT]
    patches = list(documents.get(relative, []))
    # Apply non-overlapping contextual replacements against the original document.
    spans = []
    occupied = []
    for patch in patches:
        match = patch["match"]
        replacement = patch["value"]
        key = patch.get("key")
        if key and PREFIX + "_" + key in os.environ:
            placeholder = patch.get("placeholder")
            if placeholder:
                replacement = match.replace(placeholder, os.environ[PREFIX + "_" + key])
            elif patch.get("exact"):
                replacement = os.environ[PREFIX + "_" + key]
        start = 0
        while match:
            index = text.find(match, start)
            if index < 0:
                break
            end = index + len(match)
            start = end
            if any(index < b and end > a for a, b in occupied):
                continue
            occupied.append((index, end))
            spans.append((index, end, replacement))
    out = []
    cursor = 0
    for start, end, replacement in sorted(spans):
        out.append(text[cursor:start])
        out.append(replacement)
        cursor = end
    out.append(text[cursor:])
    rendered = "".join(out)

    # Fill any remaining placeholders for which the user supplied a generic value.
    def generic(match):
        value = get(match.group(1), data=data)
        return str(value) if value is not None else match.group(0)

    # Only substitute into portions that were not already restored from context.
    if not spans:
        return re.sub(r"<([A-Z][A-Z0-9_]*)>", generic, rendered)
    out = []
    cursor = 0
    for start, end, replacement in sorted(spans):
        out.append(re.sub(r"<([A-Z][A-Z0-9_]*)>", generic, text[cursor:start]))
        out.append(replacement)
        cursor = end
    out.append(re.sub(r"<([A-Z][A-Z0-9_]*)>", generic, text[cursor:]))
    return "".join(out)


def main(argv):
    if len(argv) == 2 and argv[0] == "--get":
        value = get(argv[1])
        if value is None:
            return 1
        print(value)
        return 0
    if len(argv) > 1 or (argv and argv[0] in ("-h", "--help")):
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    requested = argv[0] if argv else "SKILL.md"
    path = requested if os.path.isabs(requested) else os.path.join(ROOT, requested)
    real = os.path.realpath(path)
    if os.path.commonpath([ROOT, real]) != ROOT:
        # Allow a path relative to the caller's current directory as well.
        alternate = os.path.realpath(requested)
        if os.path.commonpath([ROOT, alternate]) != ROOT:
            print("File is outside this skill: " + requested, file=sys.stderr)
            return 2
        real = alternate
    relative = os.path.relpath(real, ROOT).replace(os.sep, "/")
    with open(real, encoding="utf-8") as handle:
        sys.stdout.write(render(handle.read(), relative))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
