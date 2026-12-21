"""The design system: the stylesheet matches its source, colours are legible, files are well-formed.

Standard library only; needs no running service.
"""
import json
import pathlib
import re
import subprocess
import sys
import unittest
import xml.dom.minidom

ROOT = pathlib.Path(__file__).resolve().parent.parent
DS = ROOT / "design-system"
TOKENS = json.loads((DS / "tokens.json").read_text())
COLOR = {t["name"]: t["value"] for t in TOKENS["color"]["tokens"]}
SURFACES = ["bg-canvas", "bg-surface", "bg-surface-muted"]
# (foreground, grounds, floor): 4.5 for text, 3 for control borders, focus rings and marks
PAIRS = [
    ("fg-default", SURFACES + ["brand-soft", "success-bg", "warning-bg", "danger-bg", "info-bg"], 4.5),
    ("fg-muted", SURFACES + ["bg-surface-sunk"], 4.5),
    ("fg-subtle", SURFACES, 4.5),
    ("fg-link", SURFACES + ["brand-soft"], 4.5),
    ("fg-on-inverse", ["bg-inverse"], 4.5),
    ("fg-on-inverse-muted", ["bg-inverse"], 4.5),
    ("primary-fg", ["primary-bg", "primary-bg-hover", "primary-bg-active"], 4.5),
    ("emphasis-fg", ["emphasis-bg", "emphasis-bg-hover"], 4.5),
    ("success-fg", ["success-bg"], 4.5),
    ("warning-fg", ["warning-bg"], 4.5),
    ("danger-fg", ["danger-bg", "bg-surface"], 4.5),
    ("info-fg", ["info-bg"], 4.5),
    ("border-control", SURFACES, 3),
    ("border-focus", SURFACES, 3),
    ("petrol-300", ["bg-inverse"], 3),  # the focus ring inside anthracite panels
    ("brand", ["bg-canvas", "bg-surface"], 3),
    ("cat-1", ["bg-surface"], 3), ("cat-2", ["bg-surface"], 3), ("cat-3", ["bg-surface"], 3), ("cat-4", ["bg-surface"], 3),
]


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted([luminance(a), luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class DesignSystem(unittest.TestCase):
    def test_stylesheet_matches_the_tokens(self):
        done = subprocess.run([sys.executable, str(ROOT / "scripts/design_tokens.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_every_pair_is_legible_in_both_themes(self):
        low = [(fg, bg, theme, round(contrast(COLOR[fg][theme], COLOR[bg][theme]), 2))
               for fg, grounds, floor in PAIRS for bg in grounds for theme in ("light", "dark")
               if contrast(COLOR[fg][theme], COLOR[bg][theme]) < floor]
        self.assertEqual(low, [])

    def test_fonts_named_in_the_tokens_exist(self):
        for font in TOKENS["type"]["fonts"]:
            self.assertEqual((DS / font["file"]).read_bytes()[:4], b"wOF2", font["file"])

    def test_icons_and_logos_are_well_formed(self):
        files = sorted((DS / "icons").glob("*.svg")) + sorted((DS / "logos").glob("*.svg"))
        self.assertEqual(len(files), 52 + 17)
        for file in files:
            xml.dom.minidom.parse(str(file))

    def test_components_use_only_tokens_that_exist(self):
        declared = set(re.findall(r"--([A-Za-z0-9-]+):", (DS / "tokens.css").read_text() + (DS / "components.css").read_text()))
        used = set(re.findall(r"var\(--([A-Za-z0-9-]+)", (DS / "components.css").read_text()))
        self.assertEqual(used - declared, {"grid-min"})  # set by the page, with a fallback


if __name__ == "__main__":
    unittest.main()
