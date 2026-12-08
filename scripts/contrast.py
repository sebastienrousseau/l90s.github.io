#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""WCAG contrast gate for l90s.com's colour tokens.

Adapted from scripts/contrast.py in
github.com/sebastienrousseau/ssg-themes.github.io (MIT): the same ratios,
read from this site's _layouts/styles.css (the studio theme) in the light
block, the dark-system block and the explicit dark block, and the Display
P3 restatements held to the same thresholds. Text needs 7:1 (WCAG AAA),
non-text UI 3:1. Standard library only.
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
    ("--ink-muted", "--bg", AAA_TEXT, "muted text on ground"),
    ("--ink-muted", "--surface", AAA_TEXT, "muted text on surface"),
    ("--ink-muted", "--surface-soft", AAA_TEXT, "muted text on soft surface"),
    ("--accent", "--surface-soft", AAA_TEXT, "link on soft surface"),
    ("--on-accent-soft", "--accent-soft", AAA_TEXT, "badge text on accent tint"),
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


def tokens_in(css: str, selector: str) -> dict[str, str]:
    """`--name: #hex;` pairs of the first block opened by `selector`."""
    start = css.find(selector)
    if start == -1:
        return {}
    block = css[start : css.find("}", start)]
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,8})\s*;", block))


# Display P3 -> XYZ (D65), luminance row only, as in the gallery gate.
P3_Y = (0.2289745, 0.6917387, 0.0792868)


def p3_tokens(css: str, selector: str) -> dict[str, float]:
    """Luminance of each `--name: color(display-p3 r g b);` in the P3 block."""
    gamut = css.find("@media (color-gamut: p3)")
    if gamut == -1:
        return {}
    region = css[gamut:]
    start = region.find(selector)
    if start == -1:
        return {}
    block = region[start : region.find("}", start)]
    out = {}
    for name, values in re.findall(
        r"(--[a-z0-9-]+)\s*:\s*color\(display-p3\s+([0-9.\s]+)\)\s*;", block
    ):
        comps = [_linear(round(float(v) * 255)) for v in values.split()]
        out[name] = sum(w * c for w, c in zip(P3_Y, comps))
    return out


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


MODES = (
    ("light", ":root,"),
    ("dark (system)", ':root:not([data-theme="light"])'),
    ("dark", ':root[data-theme="dark"]'),
)


def p3_failures(
    mode: str, css: str, selector: str, tokens: dict[str, str]
) -> tuple[list[str], int]:
    failures, checked = [], 0
    for fg, wide in p3_tokens(css, selector).items():
        for pfg, bg, target, label in PAIRS:
            if pfg != fg or bg not in tokens:
                continue
            other = luminance(tokens[bg])
            hi, lo = max(wide, other), min(wide, other)
            got = (hi + 0.05) / (lo + 0.05)
            checked += 1
            if got + 1e-9 < target:
                failures.append(f"{mode}/p3: {label}: {got:.2f}:1, need {target}:1")
    return failures, checked


def main() -> int:
    css = STYLES.read_text(encoding="utf-8")
    failures, checked = [], 0
    if "@media (color-gamut: p3)" not in css:
        failures.append("no Display P3 block")
    for mode, selector in MODES:
        tokens = tokens_in(css, selector)
        if not tokens:
            failures.append(f"{mode}: no tokens found for `{selector}`")
            continue
        found, count = failures_for(mode, tokens)
        failures += found
        checked += count
        found, count = p3_failures(mode, css, selector, tokens)
        failures += found
        checked += count
    if failures:
        print(f"contrast: {len(failures)} failure(s)", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 1
    print(
        f"contrast: {checked} token pairs pass (text 7:1, UI 3:1) in light, dark and P3"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
