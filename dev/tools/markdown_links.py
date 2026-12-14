#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Shared Markdown targets and heading anchors for links and removal checks."""
from __future__ import annotations

import re
from collections import Counter


# Inline links + images: optional '!', [text](target "title").
LINK_RE = re.compile(r'!?\[[^\]]*\]\(\s*([^)\s]+)(?:\s+"[^"]*")?\s*\)')
# Reference definitions: [id]: target  (optionally with a title).
REFDEF_RE = re.compile(r'^\s*\[[^\]]+\]:\s*(\S+)')
_HEADING_RE = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
# Explicit Pandoc/kramdown-style anchor attribute at the end of a heading:
# ``{#some-id}``.  Group 1 is the id text (no leading #).  The pattern
# allows arbitrary whitespace before the ``{`` so ``### Title {#id}`` and
# ``### Title{#id}`` both match.
_EXPLICIT_ANCHOR_RE = re.compile(r'\s*\{#([^}]+)\}\s*$')


def targets(line: str) -> list[str]:
    """Extract the targets from one Markdown line.

    Promises:
    - Return inline link and image destinations in order, followed by the
      destination of a reference definition when the line starts with one.
    """
    found = LINK_RE.findall(line)
    if definition := REFDEF_RE.match(line):
        found.append(definition[1])
    return found


def github_slug(heading_text: str) -> str:
    """GitHub heading-anchor slug: lowercase; drop punctuation except
    hyphen / underscore; spaces -> hyphens.

    Consecutive hyphens are intentionally NOT collapsed and
    leading/trailing hyphens are NOT stripped -- this matches GitHub's
    ``github-slugger`` (``value.toLowerCase().replace(regex, '')
    .replace(/ /g, '-')``), so a heading like ``Rule 1 -- No content``
    slugs with the double hyphen the surrounding spaces produce.
    Collapsing/stripping here would diverge from GitHub and false-flag
    correct anchor links.
    Promises:
    - Return the normalized heading slug while keeping repeated hyphens.
    """
    s = heading_text.strip().lower()
    s = s.replace('`', '')                            # inline code ticks
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)    # link -> its text
    s = re.sub(r'[^\w\s-]', '', s)                    # drop punctuation
    s = s.replace(' ', '-')
    return s


def file_anchors(text: str) -> set[str]:
    """Heading anchors for a file, with GitHub's repeat-dedupe (-1, -2).

    Recognises explicit Pandoc/kramdown-style anchor attributes
    (``{#custom-id}`` at the end of the heading text): when present, the
    **literal id** (stripped of leading ``#`` and surrounding whitespace)
    is registered directly, **and** the auto-slug of the heading text
    *without* the ``{#…}`` attribute is also registered (so both forms of
    reference resolve).  Without an explicit anchor the original GitHub-
    slug behaviour is unchanged.

    This prevents the double-slug bug where a heading ``### T {#t}``
    would previously be fed into ``github_slug`` as ``T {#t}``, producing
    ``t-t`` (the braces content got mixed in), while the intended anchor
    ``#t`` silently resolved to nothing.
    Promises:
    - Return explicit and generated heading anchors outside fenced code, numbering repeats.
    """
    counts: Counter[str] = Counter()
    anchors: set[str] = set()
    in_fence = False
    for raw in text.split('\n'):
        if re.match(r'^ {0,3}(```|~~~)', raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEADING_RE.match(raw)
        if not m:
            continue
        heading_text = m.group(2)
        explicit_m = _EXPLICIT_ANCHOR_RE.search(heading_text)
        if explicit_m:
            explicit_id = explicit_m.group(1).strip()
            # Also register the auto-slug of the text *without* the
            # ``{#…}`` attribute so ``[link](#auto-slug)`` still resolves
            # even when the author added an explicit id.
            text_without_attr = heading_text[:explicit_m.start()]
            auto_base = github_slug(text_without_attr)
            if explicit_id:
                anchors.add(explicit_id)
            if auto_base:
                n = counts[auto_base]
                counts[auto_base] += 1
                anchors.add(auto_base if n == 0 else f'{auto_base}-{n}')
        else:
            base = github_slug(heading_text)
            n = counts[base]
            counts[base] += 1
            anchors.add(base if n == 0 else f'{base}-{n}')
    return anchors
