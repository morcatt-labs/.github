#!/usr/bin/env python3
"""Keeps the list of apps in profile/README.md up to date.

Names, icons and versions come from labs.morcatt.com, the same list the
site is built from. It draws a card for each app and writes the part of the page
between the two "apps" comments; the rest is edited by hand. If anything looks wrong, the page stays
as it is and the run fails.

Run: python3 -I .github/profile.py
"""
import base64
import html
import json
import os
import re
import sys
import urllib.request

SITE = "https://labs.morcatt.com"
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profile", "README.md")
# Apps whose builds are on GitHub in a repository of their own.
BUILDS = {"cattdeck": "morcatt-labs/cattdeck-releases"}
ID = re.compile(r"[a-z0-9-]{1,40}")
COLOR = re.compile(r"#[0-9a-f]{6}")
VERSION = re.compile(r"\d+(\.\d+){1,3}")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "morcatt-labs-profile"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(2_000_000)


def text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        sys.exit(f"unexpected text: {value!r}")
    return html.escape(" ".join(value.split()))


def card(app, version, icon):
    """One app as a picture: GitHub allows no styles on the page itself."""
    glow = app.get("glow", "")
    if not COLOR.fullmatch(glow):
        sys.exit(f"{app['id']}: unexpected color {glow!r}")
    round_ = 0 if app.get("square") else 22
    data = base64.b64encode(icon).decode()
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="180" height="206" viewBox="0 0 180 206">
<defs><radialGradient id="g" cx=".5" cy=".36" r=".62"><stop stop-color="{glow}" stop-opacity=".34"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect x="44" y="28" width="92" height="92" rx="{round_}"/></clipPath></defs>
<rect x=".5" y=".5" width="179" height="205" rx="24" fill="#14161a"/><rect x=".5" y=".5" width="179" height="205" rx="24" fill="url(#g)" stroke="#eef0f3" stroke-opacity=".14"/>
<image x="44" y="28" width="92" height="92" clip-path="url(#c)" href="data:image/webp;base64,{data}"/>
<g font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif" text-anchor="middle"><text x="90" y="156" font-size="19" font-weight="650" fill="#eef0f3">{text(app["name"])}</text>
<text x="90" y="179" font-size="14" fill="#a9b1ba">{version}</text></g>
</svg>
"""


def main():
    apps = json.loads(fetch(f"{SITE}/content/apps.json"))["apps"]
    releases = json.loads(fetch(f"{SITE}/content/releases.json"))
    if not apps:
        sys.exit("the list of apps is empty")
    links, files = [], {}
    for app in apps:
        name = app["id"]
        if not ID.fullmatch(name):
            sys.exit(f"unexpected id: {name!r}")
        if name in BUILDS:
            version = json.loads(fetch(f"https://api.github.com/repos/{BUILDS[name]}/releases/latest"))["tag_name"].removeprefix("v")
        else:
            version = releases.get(app.get("repo"), {}).get("version") or app.get("version")
        if not VERSION.fullmatch(version or ""):
            sys.exit(f"{name}: unexpected version {version!r}")
        icon = fetch(f"{SITE}/img/{name}.webp")
        if icon[:4] != b"RIFF" or icon[8:12] != b"WEBP":
            sys.exit(f"{name}: the icon is not a WebP picture")
        files[f"{name}.svg"] = card(app, version, icon)
        links.append(f'<a href="{SITE}/{name}/"><img src="{name}.svg" width="180" alt="{text(app["name"])} {version}"></a>')
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    new, count = re.subn(r"(?s)(<!-- apps -->\n).*?(\n<!-- /apps -->)", lambda m: m[1] + "\n".join(links) + m[2], page)
    if count != 1:
        sys.exit("the apps comments are missing from the page")
    # Everything has been checked by now, so the page and the pictures change together.
    files["README.md"] = new
    for name, content in files.items():
        with open(os.path.join(os.path.dirname(PAGE), name), "w", encoding="utf-8") as f:
            f.write(content)


if __name__ == "__main__":
    main()
