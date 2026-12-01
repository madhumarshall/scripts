# Purpose: Indexes YAML keys for YAML Config Explorer.
# How to run: Used by yaml_explorer.py; do not run this helper directly.
"""
Practical YAML key indexer for common application configuration files.

The parser is intentionally dependency-free. It preserves source lines and
indexes nested mapping keys. It is not a full YAML 1.2 implementation; see
README.md for supported syntax and known limitations.
"""

from dataclasses import dataclass
import re


KEY_PATTERN = re.compile(
    r"^(?P<indent> *)(?P<key>'(?:[^']|'')*'|\"(?:[^\"\\]|\\.)*\"|[^:#\[\]{},][^:]*?)"
    r"\s*:\s*(?P<value>.*)$"
)


@dataclass
class KeyEntry:
    line_index: int
    indent: int
    key: str
    full_key: str
    value: str
    end_line_index: int


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def _strip_comment(value):
    """Remove a YAML comment only when # is separated from the scalar."""
    quote = None
    escaped = False
    for index, char in enumerate(value):
        if quote == '"' and char == "\\" and not escaped:
            escaped = True
            continue
        if char in ("'", '"') and not escaped:
            if quote is None:
                quote = char
            elif quote == char:
                quote = None
        if char == "#" and quote is None and index > 0 and value[index - 1].isspace():
            return value[:index].rstrip()
        escaped = False
    return value.rstrip()


def parse_yaml_keys(text):
    """
    Return key entries in source order.

    Nested mapping paths are represented as parent.child.key. Empty mapping
    values are retained as entries and become parents when an indented child
    follows. Sequence contents are preserved in the source preview/section.
    """
    lines = text.splitlines()
    entries = []
    parents = []
    block_scalar_parent_indent = None

    for line_index, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))
        stripped = line.lstrip()

        if block_scalar_parent_indent is not None:
            if indent > block_scalar_parent_indent:
                continue
            block_scalar_parent_indent = None

        if stripped in ("---", "...") or stripped.startswith("--- #"):
            parents.clear()
            continue

        # Sequence item mapping: "- name: value". Index the mapping key,
        # retaining a readable sequence marker in the path.
        sequence_prefix = ""
        candidate = line
        key_indent = indent
        if stripped.startswith("- "):
            sequence_prefix = "[]"
            candidate = line[:indent] + " " + stripped[2:]
            key_indent = indent + 1

        match = KEY_PATTERN.match(candidate)
        if not match:
            continue

        raw_key = match.group("key").strip()
        if not raw_key or raw_key.startswith("-"):
            continue

        key = _unquote(raw_key)
        if not key:
            continue

        while parents and parents[-1][0] >= key_indent:
            parents.pop()

        parent_names = [name for _, name in parents]
        if sequence_prefix and parent_names:
            parent_names[-1] = parent_names[-1] + sequence_prefix
        elif sequence_prefix:
            parent_names.append(sequence_prefix)

        full_key = ".".join(parent_names + [key])
        raw_value = _strip_comment(match.group("value").strip())

        # Identify an empty mapping/sequence node by looking at the next
        # non-comment line's indentation.
        kind = None
        if raw_value == "":
            next_line = None
            next_indent = None
            for later in range(line_index + 1, len(lines)):
                probe = lines[later]
                if not probe.strip() or probe.lstrip().startswith("#"):
                    continue
                next_line = probe.lstrip()
                next_indent = len(probe) - len(probe.lstrip(" "))
                break
            if next_line is not None and next_indent > indent:
                kind = "sequence" if next_line.startswith("- ") else "mapping"
                display_value = f"({kind})"
            else:
                display_value = "null"
        else:
            display_value = raw_value

        # For block scalar values, include the indented content in the copied
        # value, but do not interpret those content lines as YAML keys.
        if raw_value.startswith(("|", ">")):
            block_lines = []
            for later in range(line_index + 1, len(lines)):
                probe = lines[later]
                if probe.strip():
                    probe_indent = len(probe) - len(probe.lstrip(" "))
                    if probe_indent <= indent:
                        break
                block_lines.append(probe)
            display_value = raw_value + ("\n" + "\n".join(block_lines) if block_lines else "")
            block_scalar_parent_indent = indent

        # Determine the source extent of this key's indented section.
        end_line = len(lines) - 1
        for later in range(line_index + 1, len(lines)):
            probe = lines[later]
            if not probe.strip() or probe.lstrip().startswith("#"):
                continue
            probe_indent = len(probe) - len(probe.lstrip(" "))
            if probe_indent <= indent:
                end_line = later - 1
                break

        entries.append(KeyEntry(
            line_index=line_index,
            indent=indent,
            key=key,
            full_key=full_key,
            value=display_value,
            end_line_index=max(line_index, end_line),
        ))

        if kind in ("mapping", "sequence"):
            parents.append((key_indent, key))

    return entries
