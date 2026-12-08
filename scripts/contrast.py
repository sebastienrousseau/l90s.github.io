#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""WCAG contrast gate for l90s.com's colour tokens.

Adapted from scripts/contrast.py in
github.com/sebastienrousseau/ssg-themes.github.io (MIT): the same ratios,
read from this site's _layouts/styles.css in light mode and in the
prefers-color-scheme dark block. Text needs 7:1 (WCAG AAA), non-text UI
3:1. Standard library only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

AAA_TEXT = 7.0
UI_NONTEXT = 3.0
STYLES = Path(__file__).resolve().parent.parent / "_layouts" / "styles.css"

PAIRS = [
    ("--ink", "--bg", AAA_TEXT, "body text on page ground"),
    ("--ink", "--surface", AAA_TEXT, "body text on surface"),
    ("--ink-soft", "--bg", AAA_TEXT, "secondary text on ground"),
    ("--ink-soft", "--surface", AAA_TEXT, "secondary text on surface"),
    ("--accent", "--bg", AAA_TEXT, "link on ground"),
    ("--accent", "--surface", AAA_TEXT, "link on surface"),
    ("--accent-hover", "--bg", AAA_TEXT, "hovered link on ground"),
    ("--accent-hover", "--surface", AAA_TEXT, "hovered link on surface"),
    ("--accent-ink", "--accent", AAA_TEXT, "button label on accent"),
    ("--accent-ink", "--accent-hover", AAA_TEXT, "button label on hovered accent"),
    ("--focus", "--bg", UI_NONTEXT, "focus ring against ground"),
    ("--focus", "--surface", UI_NONTEXT, "focus ring against surface"),
    ("--line", "--bg", UI_NONTEXT, "control border against ground"),
    ("--line", "--surface", UI_NONTEXT, "control border against surface"),
    ("--hero-ink", "--hero-bg", AAA_TEXT, "masthead text on navy"),
    ("--hero-ink-soft", "--hero-bg", AAA_TEXT, "masthead lead on navy"),
    ("--hero-accent", "--hero-bg", AAA_TEXT, "eyebrow on navy"),
    ("--hero-line", "--hero-bg", UI_NONTEXT, "secondary button border on navy"),
    ("--hero-button-ink", "--hero-button-bg", AAA_TEXT, "hero button label"),
]


def _linear(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def ratio(fg: str, bg: str) -> float:
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def tokens_after(css: str, marker: str) -> dict[str, str]:
    """`--name: #hex;` pairs of the first `:root {` block after `marker`."""
    start = css.find(marker)
    if start == -1:
        return {}
    start = css.find(":root {", start)
    block = css[start : css.find("}", start)]
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,8})\s*;", block))


def failures_for(mode: str, tokens: dict[str, str]) -> tuple[list[str], int]:
    failures, checked = [], 0
    for fg, bg, target, label in PAIRS:
        if fg not in tokens or bg not in tokens:
            failures.append(f"{mode}: {fg} or {bg} not declared ({label})")
            continue
        got = ratio(tokens[fg], tokens[bg])
        checked += 1
        if got + 1e-9 < target:
            failures.append(
                f"{mode}: {label}: {tokens[fg]} on {tokens[bg]} = {got:.2f}:1, need {target}:1"
            )
    return failures, checked


def main() -> int:
    css = STYLES.read_text(encoding="utf-8")
    failures, checked = [], 0
    for mode, marker in (
        ("light", "/*!"),
        ("dark", "@media (prefers-color-scheme: dark)"),
    ):
        tokens = tokens_after(css, marker)
        if not tokens:
            failures.append(f"{mode}: no tokens found after `{marker}`")
            continue
        found, count = failures_for(mode, tokens)
        failures += found
        checked += count
    if failures:
        print(f"contrast: {len(failures)} failure(s)", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 1
    print(f"contrast: {checked} token pairs pass (text 7:1, UI 3:1) in light and dark")
    return 0


if __name__ == "__main__":
    sys.exit(main())
