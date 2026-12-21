#!/usr/bin/env python3
"""Writes design-system/tokens.css from design-system/tokens.json. --check fails if the file is out of date."""
import json
import pathlib
import sys

DIR = pathlib.Path(__file__).resolve().parent.parent / "design-system"


def css():
    t = json.loads((DIR / "tokens.json").read_text())
    themed = t["color"]["tokens"] + t["shadow"]["tokens"]
    first, *others = [theme["id"] for theme in t["color"]["themes"]]

    def block(theme):
        return "".join(f"--{x['name']}:{x['value'].get(theme, x['value'][first])};" for x in themed)

    out = ["/* Noventis design system - generated from tokens.json by scripts/design_tokens.py, do not edit */",
           f':root,[data-theme="{first}"]{{color-scheme:{first};{block(first)}}}']
    for theme in others:
        out.append(f'[data-theme="{theme}"]{{color-scheme:{theme};{block(theme)}}}')
    # with no data-theme on <html> the page follows the operating system
    out.append("@media (prefers-color-scheme:dark){:root:not([data-theme]){color-scheme:dark;" + block("dark") + "}}")
    plain = "".join(f"--{x['name']}:{x['value']};" for k in ("spacing", "radius", "layout") for x in t[k]["tokens"])
    fonts = "".join(f"--font-{k}:{v};" for k, v in t["type"]["families"].items())
    out.append(f":root{{{plain}{fonts}}}")
    for f in t["type"]["fonts"]:
        out.append(f'@font-face{{font-family:"{f["family"]}";src:url("{f["file"]}") format("woff2");'
                   f'font-weight:{f["weight"]};font-style:{f["style"]};font-display:swap}}')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    target = DIR / "tokens.css"
    if "--check" in sys.argv:
        sys.exit(0 if target.exists() and target.read_text() == css() else "design-system/tokens.css is out of date")
    target.write_text(css())
